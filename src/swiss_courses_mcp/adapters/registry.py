"""The list of adapters the server ships with."""

from swiss_courses_mcp.adapters.base import Adapter
from swiss_courses_mcp.adapters.basel import BaselAdapter
from swiss_courses_mcp.adapters.bfh import BFHAdapter
from swiss_courses_mcp.adapters.epfl import EPFLAdapter
from swiss_courses_mcp.adapters.eth import ETHAdapter
from swiss_courses_mcp.adapters.fhnw import FHNWAdapter
from swiss_courses_mcp.adapters.hesso import HESSOAdapter
from swiss_courses_mcp.adapters.ost import OSTAdapter
from swiss_courses_mcp.adapters.supsi import SUPSIAdapter
from swiss_courses_mcp.adapters.unibe import UnibeAdapter
from swiss_courses_mcp.adapters.unidistance import UniDistanceAdapter
from swiss_courses_mcp.adapters.unifr import UnifrAdapter
from swiss_courses_mcp.adapters.unige import UNIGEAdapter
from swiss_courses_mcp.adapters.unilu import UniluAdapter
from swiss_courses_mcp.adapters.unine import UnineAdapter
from swiss_courses_mcp.adapters.usi import USIAdapter
from swiss_courses_mcp.adapters.uzh import UZHAdapter
from swiss_courses_mcp.adapters.zhdk import ZHdKAdapter
from swiss_courses_mcp.core.http import Fetcher

ADAPTER_TYPES: tuple[type[Adapter], ...] = (
    # One line per adapter, sorted by class name, so parallel additions merge cleanly.
    BFHAdapter,
    BaselAdapter,
    EPFLAdapter,
    ETHAdapter,
    FHNWAdapter,
    HESSOAdapter,
    OSTAdapter,
    SUPSIAdapter,
    UNIGEAdapter,
    USIAdapter,
    UZHAdapter,
    UniDistanceAdapter,
    UnibeAdapter,
    UnifrAdapter,
    UniluAdapter,
    UnineAdapter,
    ZHdKAdapter,
)


def build_adapters(fetcher: Fetcher) -> list[Adapter]:
    """Instantiate every adapter around one shared fetcher."""
    return [adapter_type(fetcher) for adapter_type in ADAPTER_TYPES]
