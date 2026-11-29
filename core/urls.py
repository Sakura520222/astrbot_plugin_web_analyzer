"""Recognize chat links, parse HTTP URLs and check destination policies."""

import ipaddress
import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

import idna

_TEXT_BREAK = r"""\s\x00-\x1f\x7f<>"`，。！？、；：（）【】《》「」『』“”‘’"""
_AUTHORITY_CHAR = rf"[^{_TEXT_BREAK}/?#,;!()\[\]{{}}'*~]"
_AUTHORITY = re.compile(rf"(?:\[[0-9a-f:.]+\])?{_AUTHORITY_CHAR}*", re.I)
_TAIL = re.compile(rf"[/#?][^{_TEXT_BREAK}]*")
_SCHEME_START = (
    r"(?<![a-z0-9_+@./%\\-])"
    r"(?P<prefix>(?:[a-z][a-z0-9+.-]*:)?//|(?:mailto|data|tel|file):)"
)
_SCHEME = re.compile(_SCHEME_START, re.I)
_LABEL = r"[\ẁ-ͯ-]"
_BARE_START = (
    r"(?<![\ẁ-ͯ+@.．｡/%\\-])"
    rf"(?={_LABEL}+(?:[.．｡]{_LABEL}+)+|localhost\b|\[[0-9a-f]*:)"
)
_LINK_START = re.compile(rf"{_SCHEME_START}|{_BARE_START}", re.I)
_TRAILING = ".,;:!?"
_CLOSERS = {")": "(", "]": "[", "}": "{"}
_INVALID_URL_CHAR = re.compile(r"""[\s\x00-\x1f\x7f-\x9f<>"`\\]""")
_NUMERIC_LABEL = re.compile(r"(?:[0-9]+|0x[0-9a-f]*)")
_ROOT_TLDS = frozenset(
    line.lower()
    for line in Path(__file__)
    .with_name("tlds-alpha-by-domain.txt")
    .read_text(encoding="ascii")
    .splitlines()
    if line and not line.startswith("#")
)


@dataclass(frozen=True, slots=True)
class WebURL:
    """A parsed URL with an ASCII destination host for policy checks.

    Attributes:
        scheme: HTTP or HTTPS scheme in lower case.
        authority: Normalized host and any explicit port for navigation.
        host: ASCII host without IPv6 brackets or a DNS root dot.
        port: Effective TCP port, including scheme defaults.
        tail: Original path, query and fragment, including delimiters.
        address: IP used for destination checks, with mapped IPv6 reduced to IPv4;
            None for a DNS name.
    """

    scheme: str
    authority: str
    host: str
    port: int
    tail: str
    address: ipaddress.IPv4Address | ipaddress.IPv6Address | None

    @property
    def url(self) -> str:
        """Return the navigation URL, preserving the original tail."""
        return f"{self.scheme}://{self.authority}{self.tail}"


def extract_urls(
    text: str, enable_no_protocol: bool = False, default_protocol: str = "https"
) -> list[str]:
    """Scan chat text in order without applying network access policy.

    Args:
        text: Chat or command text, optionally with punctuation or wrappers.
        enable_no_protocol: Allow inferred URLs in addition to HTTP(S) URLs.
        default_protocol: Scheme to assign to inferred URLs.

    Returns:
        Syntactically valid links with schemes, in message order.
    """
    urls = []
    starts = _LINK_START if enable_no_protocol else _SCHEME
    pos = 0
    while start := starts.search(text, pos):
        prefix = (start["prefix"] or "").lower()
        authority = _AUTHORITY.match(text, start.end())
        assert authority is not None  # An empty authority is also a match.
        tail = _TAIL.match(text, authority.end())
        at = start.start()
        pos = max(at + 1, tail.end() if tail else authority.end())
        if not authority[0] or prefix not in ("", "//", "http://", "https://"):
            continue

        opener = text[at - 1] if at else ""
        if opener == "[" and (label_end := text.find("](", at, pos + 2)) >= 0:
            # A URL-shaped Markdown label is not a second destination.
            pos = label_end + 2
            continue
        candidate = text[at:pos]
        if not (opener == "<" and text.startswith(">", pos)):
            wrapper = next(
                (mark for mark in ("**", "~~", "*", "'") if text.endswith(mark, 0, at)),
                "",
            )
            candidate = _trim_chat_suffix(candidate, wrapper)
        explicit = prefix in ("http://", "https://")
        if not explicit:
            if not enable_no_protocol or default_protocol not in ("http", "https"):
                continue
            candidate = f"{default_protocol}://{candidate.removeprefix('//')}"
        parsed = parse_url(candidate)
        if parsed is None:
            continue
        if not explicit and prefix != "//" and not parsed.address:
            _, dot, tld = parsed.host.rpartition(".")
            if (
                parsed.host != "localhost"
                and tld != "localhost"
                and not (dot and tld in _ROOT_TLDS)
            ):
                continue
        urls.append(candidate)
    return urls


def _trim_chat_suffix(candidate: str, wrapper: str) -> str:
    """Remove prose punctuation and unpaired closing delimiters from a suffix.

    Args:
        candidate: Text span beginning at the scheme or hostname.
        wrapper: Optional leading quote or Markdown emphasis marker.

    Returns:
        Candidate with external delimiters removed.
    """
    candidate = candidate.rstrip(_TRAILING)
    if wrapper:
        candidate = candidate.removesuffix(wrapper).rstrip(_TRAILING)
    if not candidate or candidate[-1] not in _CLOSERS:
        return candidate
    stack = []
    unmatched = set()
    for i, char in enumerate(candidate):
        if char in "([{":
            stack.append(char)
        elif char in _CLOSERS:
            if stack and stack[-1] == _CLOSERS[char]:
                stack.pop()
            else:
                unmatched.add(i)
    end = len(candidate)
    while end and (end - 1 in unmatched or candidate[end - 1] in _TRAILING):
        end -= 1
    return candidate[:end]


def parse_url(url: str) -> WebURL | None:
    """Parse a complete HTTP(S) URL without repairing malformed authorities.

    Args:
        url: A complete URL, not a chat text span.

    Returns:
        The parsed request URL, or None for invalid or ambiguous syntax.
    """
    if _INVALID_URL_CHAR.search(url):
        return None
    try:
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            return None
        if "@" in parts.netloc or "%" in parts.netloc or parts.netloc.endswith(":"):
            return None
        port = parts.port
        if port == 0:
            return None
        if parts.netloc.startswith("["):
            suffix = parts.netloc.partition("]")[2]
            if suffix and not suffix.startswith(":"):
                return None
            ipv6 = ipaddress.IPv6Address(parts.hostname)
            host = str(ipv6)
            authority = f"[{host}]"
            # Match mapped addresses as IPv4 without changing the HTTP authority.
            address = ipv6.ipv4_mapped or ipv6
        else:
            raw_host = parts.netloc.partition(":")[0]
            if "[" in raw_host or "]" in raw_host or len(raw_host) > 1024:
                return None
            authority = idna.encode(raw_host, uts46=True).decode("ascii")
            host = authority.removesuffix(".")
            try:
                address = ipaddress.IPv4Address(host)
            except ValueError:
                # Do not hand legacy numeric IPv4 forms to a more permissive client.
                if _NUMERIC_LABEL.fullmatch(host.rsplit(".", 1)[-1]):
                    return None
                address = None
            else:
                authority = str(address)
    except (ValueError, UnicodeError):
        return None

    if port is not None:
        authority += f":{port}"
    return WebURL(
        parts.scheme,
        authority,
        host,
        port if port is not None else (443 if parts.scheme == "https" else 80),
        url[len(parts.scheme) + 3 + len(parts.netloc) :],
        address,
    )


def check_url(
    url: str,
    allow_local: bool = False,
    allowed_domains: Sequence[str] = (),
    blocked_domains: Sequence[str] = (),
) -> WebURL | None:
    """Check the parsed destination against literal and domain rules.

    Args:
        url: Complete HTTP(S) URL to check.
        allow_local: Permit local and private literals and localhost names.
        allowed_domains: Optional hostname or IP rules limiting allowed targets.
        blocked_domains: Hostname or IP rules that take precedence over allows.

    Returns:
        The parsed URL if allowed, otherwise None. No DNS lookup is performed.
    """
    parsed = parse_url(url)
    if parsed is None:
        return None
    if not allow_local:
        ip = parsed.address
        if parsed.host == "localhost" or parsed.host.endswith(".localhost"):
            return None
        if ip and (not ip.is_global or ip.is_multicast or ip.is_reserved):
            return None
    if _matches_domain(parsed, blocked_domains):
        return None
    if allowed_domains and not _matches_domain(parsed, allowed_domains):
        return None
    return parsed


def _matches_domain(url: WebURL, rules: Sequence[str]) -> bool:
    """Match exact IPs or hostname labels, optionally restricted to one port.

    Args:
        url: Parsed URL being checked.
        rules: Domain or IP rules, optionally with a port.

    Returns:
        Whether a rule matches the actual destination.
    """
    for rule in rules:
        rule = rule.strip()
        if not rule or any(c in rule for c in "/?#"):
            continue
        if rule.count(":") > 1 and not rule.startswith("["):
            rule = f"[{rule}]"
        parsed = parse_url(f"https://{rule}")
        if parsed is None:
            continue
        has_port = ":" in rule.split("]")[-1]
        if has_port and url.port != parsed.port:
            continue
        if parsed.address is not None:
            if url.address == parsed.address:
                return True
        elif url.address is None and (
            url.host == parsed.host or url.host.endswith("." + parsed.host)
        ):
            return True
    return False


def parse_domain_list(domain_text: str) -> list[str]:
    """把多行域名文本解析为列表，过滤空行和空白。"""
    if not domain_text:
        return []
    return [domain.strip() for domain in str(domain_text).split("\n") if domain.strip()]


def parse_group_list(group_text: str) -> list[str]:
    """把多行群号文本解析为列表。"""
    if not group_text:
        return []
    return [group.strip() for group in str(group_text).split("\n") if group.strip()]


def is_container_environment() -> bool:
    """检测当前是否运行在需要禁用浏览器沙箱的容器环境。

    检测顺序：Windows 直接返回 False → Docker → cgroup → Kubernetes →
    root 用户 → 用户命名空间 → systemd-nspawn。首次匹配即返回。

    Returns:
        True 表示检测到容器或受限环境。
    """
    import os
    import sys

    if sys.platform == "win32":
        return False

    if os.path.exists("/.dockerenv"):
        return True

    try:
        with open("/proc/1/cgroup") as f:
            cgroup_content = f.read().lower()
        container_keywords = ("docker", "containerd", "lxc", "kubepods")
        if any(kw in cgroup_content for kw in container_keywords):
            return True
    except OSError:
        pass

    if os.environ.get("KUBERNETES_SERVICE_HOST"):
        return True

    try:
        if os.getuid() == 0:
            return True
    except AttributeError:
        pass

    try:
        with open("/proc/self/uid_map") as f:
            uid_map = f.read().strip()
        parts = uid_map.split()
        if len(parts) >= 2 and (parts[0] != "0" or parts[1] != "0"):
            return True
    except OSError:
        pass

    try:
        container_env = os.environ.get("container", "")
        known_container_types = (
            "docker",
            "lxc",
            "lxc-libvirt",
            "systemd-nspawn",
            "podman",
        )
        if container_env and container_env in known_container_types:
            return True
        if os.path.exists("/run/systemd/container"):
            with open("/run/systemd/container") as f:
                content = f.read().strip()
            if content and content in known_container_types:
                return True
    except OSError:
        pass

    return False
