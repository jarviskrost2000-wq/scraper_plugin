from importlib.metadata import version

from .run import scrape

__version__ = version("peyro_scraper")
__all__ = ["scrape", "__version__"]