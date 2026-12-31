"""
Database driver fallback.

Django talks to MySQL through `mysqlclient`. On some computers (often Windows)
mysqlclient is hard to install. If it is missing, we fall back to PyMySQL,
which is pure Python and installs everywhere:   pip install pymysql
"""
try:
    import MySQLdb  # noqa: F401  (mysqlclient is installed - nothing to do)
except ImportError:
    try:
        import pymysql

        # Django checks the driver version, so we tell it PyMySQL is compatible.
        pymysql.version_info = (2, 2, 1, "final", 0)
        pymysql.install_as_MySQLdb()
    except ImportError:
        pass
