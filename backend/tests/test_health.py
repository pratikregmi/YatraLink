from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_endpoint_returns_expected_payload() -> None:
    response = client.get('/api/v1/health')

    assert response.status_code == 200
    assert response.json() == {
        'status': 'ok',
        'service': 'yatraone-api',
    }


def test_cors_origins_accept_comma_separated_and_json_forms() -> None:
    from app.config import Settings

    comma = Settings(BACKEND_CORS_ORIGINS='http://localhost:5173, http://127.0.0.1:5180/')
    assert comma.backend_cors_origins == ['http://localhost:5173', 'http://127.0.0.1:5180']
    as_json = Settings(BACKEND_CORS_ORIGINS='["http://127.0.0.1:5180","http://localhost:5180"]', FRONTEND_URL=None)
    assert as_json.backend_cors_origins == ['http://127.0.0.1:5180', 'http://localhost:5180']
    assert as_json.public_frontend_url == 'http://127.0.0.1:5180'


def test_development_cors_allows_any_local_port_but_not_other_sites() -> None:
    def preflight(origin: str) -> int:
        return client.options(
            '/api/v1/auth/tourist/signup',
            headers={'Origin': origin, 'Access-Control-Request-Method': 'POST'},
        ).status_code

    assert preflight('http://127.0.0.1:5181') == 200
    assert preflight('http://localhost:5190') == 200
    assert preflight('https://evil.example.com') == 400
    assert preflight('http://127.0.0.1.evil.com') == 400
