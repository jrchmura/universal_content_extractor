"""Enumerations for Universal Content Extractor."""

from enum import Enum


class ConnectorMode(str, Enum):
    """Connection mode for data sources."""
    API = "api"
    BROWSER_SESSION = "browser_session"


class AuthMethod(str, Enum):
    """Authentication method for data sources."""
    TOKEN = "token"
    OAUTH = "oauth"
    BROWSER_AUTH = "browser_auth"
    NONE = "none"


class ProvenanceType(str, Enum):
    """Content origin classification."""
    SYSTEM_VERIFIED = "system_verified"
    USER_ASSERTED = "user_asserted"


class ReviewStatus(str, Enum):
    """Review status based on confidence score."""
    AUTONOMOUS = "AUTONOMOUS"  # ≥95
    HUMAN_REVIEW = "HUMAN_REVIEW"  # 80-94
    ESCALATE = "ESCALATE"  # <80


class DeduplicationClass(str, Enum):
    """Deduplication classification for content."""
    NET_NEW = "NET-NEW"
    ENRICHED = "ENRICHED"
    DUPLICATE = "DUPLICATE"


class QualityGateStatus(str, Enum):
    """Quality gate validation status."""
    PASS = "PASS"
    PARTIAL = "PARTIAL"
    FAIL = "FAIL"


class DestinationType(str, Enum):
    """Output destination type."""
    LOCAL_FILESYSTEM = "local"
    S3 = "s3"
    GOOGLE_DRIVE = "google_drive"
    SHAREPOINT = "sharepoint"
    ONEDRIVE = "onedrive"
    CONFLUENCE = "confluence"
    AMAZON_Q = "amazon_q"
    IDC = "idc"
    WEBCRAWLER = "webcrawler"


class WriteMode(str, Enum):
    """Write behavior for existing files."""
    OVERWRITE = "overwrite"
    APPEND = "append"
    VERSIONED = "versioned"


class RefreshCadence(str, Enum):
    """Extraction refresh frequency."""
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


class BrowserType(str, Enum):
    """Browser type for CDP attachment."""
    CHROME = "chrome"
    FIREFOX = "firefox"
