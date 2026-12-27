"""Last line of defence for errors no handler expected.

Sits inside the CORS middleware, so even a crash answers with CORS headers and a JSON
`detail` the frontend can show, instead of a bare text 500 the browser would block.
The traceback goes to the server log; the response never includes it.
"""

import logging

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = logging.getLogger('app.errors')

UNEXPECTED_DETAIL = 'Something went wrong on our side. Please try again in a moment.'


class UnexpectedErrorMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope['type'] != 'http':
            await self.app(scope, receive, send)
            return
        started = False

        async def tracking_send(message: Message) -> None:
            nonlocal started
            if message['type'] == 'http.response.start':
                started = True
            await send(message)

        try:
            await self.app(scope, receive, tracking_send)
        except Exception:
            logger.exception('Unhandled error on %s %s', scope.get('method'), scope.get('path'))
            if started:
                # Part of the response is already sent; nothing sensible can replace it.
                raise
            await JSONResponse(status_code=500, content={'detail': UNEXPECTED_DETAIL})(scope, receive, send)
