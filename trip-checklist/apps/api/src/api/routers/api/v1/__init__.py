"""The versioned, workspace-facing API.

The Studio gateway authenticates every caller before the request reaches the app, so this group
declares no app-level dependency of its own; everything beneath `/api/v1` is a signed-in
workspace member's.
"""

from fastapi.params import Depends

dependencies: tuple[Depends, ...] = ()
