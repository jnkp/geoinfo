"""API routes package.

This package contains FastAPI routers for the Finnish Statistics API:
- datasets.py: CRUD operations for dataset metadata
- statistics.py: Query statistics with multi-dimensional filtering
- dimensions.py: Dimension lookups for regions and industries
- fetch.py: CRUD operations for fetch configurations and StatFin API browsing
- export.py: PDF report generation from analysis data
"""

from api.routes.datasets import router as datasets_router
from api.routes.dimensions import router as dimensions_router
from api.routes.export import router as export_router
from api.routes.fetch import router as fetch_router, statfin_router
from api.routes.statistics import router as statistics_router

__all__ = [
    "datasets_router",
    "dimensions_router",
    "export_router",
    "fetch_router",
    "statfin_router",
    "statistics_router",
]
