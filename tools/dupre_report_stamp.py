"""Keep the release checker strict when replay reports contain Counters."""
from time_dupre_advanced_regular import stamp as _stamp


def plain(value):
    """Convert Python container types to their JSON counterparts before comparison."""
    if isinstance(value,dict):
        return {k:plain(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):
        return [plain(v) for v in value]
    return value


def stamp(path,data,write):
    _stamp(path,plain(data),write)
