"""Hexagonal boundaries, checked on every test run.

- Application code (`app/core`, each feature's `service.py` and `ports.py`) knows no
  framework and no adapter: it talks to the outside only through ports.
- Routers (inbound adapters) reach storage only through services, never repositories.
- The domain depends on nothing in the application or adapters.
"""

import ast
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / 'app'

FRAMEWORKS = ('fastapi', 'starlette', 'sqlalchemy', 'jwt', 'argon2', 'bcrypt', 'smtplib')
ADAPTER_MODULES = (
    'router',
    'repository',
    'wiring',
    'static_catalog',
    'media_storage',
    'presenters',
    'schemas',
    'dependencies',
    'seeding',
)


def imports_of(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(), filename=str(path))
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.append(node.module)
    return found


def is_adapter(module: str) -> bool:
    if module.startswith('app.adapters'):
        return True
    last = module.rsplit('.', 1)[-1]
    return module.startswith('app.features.') and (last in ADAPTER_MODULES or last.endswith('_repository'))


def application_files() -> list[Path]:
    files = list((APP / 'core').rglob('*.py'))
    for feature in (APP / 'features').iterdir():
        files.extend(path for name in ('service.py', 'ports.py') if (path := feature / name).exists())
    return files


def test_application_layer_has_no_framework_or_adapter_imports() -> None:
    problems = []
    for path in application_files():
        for module in imports_of(path):
            if module.split('.')[0] in FRAMEWORKS or is_adapter(module):
                problems.append(f'{path.relative_to(APP)} imports {module}')
    assert not problems, '\n'.join(problems)


def test_every_feature_service_has_ports() -> None:
    missing = [
        feature.name
        for feature in (APP / 'features').iterdir()
        if (feature / 'service.py').exists() and not (feature / 'ports.py').exists()
    ]
    assert not missing


def test_routers_do_not_touch_repositories() -> None:
    problems = []
    for router in (APP / 'features').glob('*/router.py'):
        for module in imports_of(router):
            last = module.rsplit('.', 1)[-1]
            if last == 'repository' or last.endswith('_repository') or module.startswith('app.adapters.persistence.unit_of_work'):
                problems.append(f'{router.relative_to(APP)} imports {module}')
    assert not problems, '\n'.join(problems)


def test_domain_depends_on_nothing_inside_the_app() -> None:
    problems = [
        f'{path.relative_to(APP)} imports {module}'
        for path in (APP / 'domain').rglob('*.py')
        for module in imports_of(path)
        if module.startswith(('app.features', 'app.adapters', 'app.core'))
    ]
    assert not problems, '\n'.join(problems)


def test_services_do_not_build_their_own_adapters() -> None:
    """Services get their collaborators injected; only wiring modules construct them."""
    problems = []
    for feature in (APP / 'features').iterdir():
        service = feature / 'service.py'
        if not service.exists():
            continue
        tree = ast.parse(service.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id.endswith(('Repository', 'Mailer', 'Notifier')):
                problems.append(f'{service.relative_to(APP)} builds {node.func.id}')
    assert not problems, '\n'.join(problems)
