from .start import router as start_router
from .absence import router as absence_router
from .common import router as common_router
from .student_details import router as student_details_router
from .calendar_handler import router as calendar_router
from .absence_editing import router as absence_editing_router

__all__ = [
    'start_router', 
    'absence_router', 
    'common_router', 
    'student_details_router', 
    'calendar_router',
    'absence_editing_router'
]