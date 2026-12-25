from app.core.config import LOCAL_DATABASE_URL, resolve_database_url


def test_missing_database_url_uses_local_sqlite():
    assert resolve_database_url(None, running_on_render=False) == LOCAL_DATABASE_URL


def test_render_private_database_url_uses_local_sqlite_off_render():
    url = "postgresql://user:password@dpg-example-a/db_name"

    assert resolve_database_url(url, running_on_render=False) == LOCAL_DATABASE_URL


def test_render_private_database_url_is_kept_on_render():
    url = "postgresql://user:password@dpg-example-a/db_name"

    assert resolve_database_url(url, running_on_render=True) == url


def test_legacy_postgres_scheme_is_normalized():
    url = "postgres://user:password@example.com/db_name"

    assert (
        resolve_database_url(url, running_on_render=False)
        == "postgresql://user:password@example.com/db_name"
    )
