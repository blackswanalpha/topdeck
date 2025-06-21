"""Version information for TopDeck."""

__version__ = "1.0.0"
__version_info__ = (1, 0, 0)

# Build information
BUILD_DATE = "2024-01-01"
BUILD_COMMIT = "main"
BUILD_BRANCH = "main"

# Application metadata
APP_NAME = "TopDeck"
APP_DESCRIPTION = "Comprehensive Linux Desktop System Monitor"
APP_AUTHOR = "Victor Mbugua"
APP_LICENSE = "MIT"
APP_URL = "https://github.com/blackswanalpha/topdeck"

def get_version_string():
    """Get formatted version string."""
    return f"{APP_NAME} v{__version__}"

def get_full_version_info():
    """Get full version information."""
    return {
        "version": __version__,
        "version_info": __version_info__,
        "build_date": BUILD_DATE,
        "build_commit": BUILD_COMMIT,
        "build_branch": BUILD_BRANCH,
        "app_name": APP_NAME,
        "description": APP_DESCRIPTION,
        "author": APP_AUTHOR,
        "license": APP_LICENSE,
        "url": APP_URL
    }
