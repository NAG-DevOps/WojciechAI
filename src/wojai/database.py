"""Explicit, operator-approved database access; never exposed as a model tool."""

import os
import ssl


MAX_ROWS = 100


def execute_query(config, name, sql, params, approved=False):
    """Execute one approved request using the privileges of the database account."""
    if not approved:
        raise ValueError("Database execution requires explicit approval.")
    settings = config.get("databases", {}).get(name)
    if not settings or not settings.get("enabled", False):
        raise ValueError("Database profile is unknown or disabled.")
    if not isinstance(sql, str) or not sql.strip() or not isinstance(params, list):
        raise ValueError("A non-empty SQL statement and a JSON array of parameters are required.")
    password = os.environ.get(settings["password_env"])
    if not password:
        raise ValueError("The configured database password environment variable is not set.")

    driver = settings["driver"]
    try:
        if driver == "postgresql":
            import psycopg

            connect = psycopg.connect
        else:
            import pymysql

            connect = pymysql.connect
    except ImportError as exc:
        raise ValueError("Install WojAI with the database extra to use database connections.") from exc

    options = {
        "host": settings["host"],
        "port": settings.get("port", 5432 if driver == "postgresql" else 3306),
        "user": settings["user"],
        "password": password,
        "connect_timeout": 10,
    }
    if driver == "postgresql":
        options.update(dbname=settings["database"], sslmode="verify-full" if settings.get("tls", True) else "disable")
    else:
        options.update(database=settings["database"], cursorclass=pymysql.cursors.SSCursor)
        if settings.get("tls", True):
            options["ssl"] = ssl.create_default_context()
        else:
            options["ssl_disabled"] = True

    # Driver errors can contain SQL, connection details, or credentials.
    # Do not include them in the user-facing error or observation log.
    connection = None
    try:
        connection = connect(**options)
        cursor = connection.cursor()
        try:
            if params:
                cursor.execute(sql, tuple(params))
            else:
                cursor.execute(sql)
            if cursor.description:
                rows = cursor.fetchmany(MAX_ROWS + 1)
                result = {
                    "columns": [column[0] for column in cursor.description],
                    "rows": rows[:MAX_ROWS],
                    "truncated": len(rows) > MAX_ROWS,
                }
            else:
                result = {"rowcount": cursor.rowcount}
        finally:
            cursor.close()
        connection.commit()
        return result
    except Exception:
        if connection is not None:
            try:
                connection.rollback()
            except Exception:
                pass
        raise ValueError("Database request failed; check the connection, permissions, and SQL.") from None
    finally:
        if connection is not None:
            try:
                connection.close()
            except Exception:
                pass
