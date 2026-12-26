"""
Database
--------
Reusable SQL Server connection class.

Usage Example:
--------------
    from database import Database

    db = Database(
        server='dasql2022',
        database='DANET1'
    )

    # Inline SQL
    df = db.query('SELECT TOP 10 * FROM PCMSBotLogs')

    # Run a SQL file:
    df = db.query('SampleQuery.sql', is_file=True)

    # Execute a write operation
    db.execute(
        "INSERT INTO PCMSBotLogs (Workflow, PCMSLink, Parameters, Result, ResultNotes, CreatedBy) VALUES (:Workflow, :PCMSLink, :Parameters, :Result, :ResultNotes, :CreatedBy)",
        params={
            "Workflow": "MyWorkflow",
            "PCMSLink": "MyPCMSLink",
            "Parameters": "MyParameters",
            "Result": "MyResult",
            "ResultNotes": "MyResultNotes",
            "CreatedBy": "MyUser"
        }
    )

Notes
---------------
- Any SQL files should be saved inside `database/queries/`
- SQL parameters must use SQLAlchemy's named parameter syntax (`:param`) to avoid SQL injection
- If additional database functionality is needed (logging, retries, etc), extend this class
"""

import pyodbc
import pandas as pd
from sqlalchemy import create_engine, text
import urllib
from pathlib import Path

class Database:
    """
    Reusable SQL Server connection class used for connecting to a database, executing queries, and
    loading SQL files within the project. This class wraps SQLAlchemy's engine and contains methods for running CRUD
    operations against our on-prem Microsoft SQL Server.
    """
    def __init__(self, server: str, database: str):
        """Initialize a new Database

        Args:
            server (str): The server name
            database (str): The database name
        """
        self.connection_string = self._build_connection_string(server, database)
        self.engine = create_engine(self.connection_string, pool_pre_ping=True)
        self.sql_dir = (Path(__file__).parent / "queries").resolve()

    def _get_sql_driver(self) -> str:
        """Picks the best available SQL Server ODBC driver from the user

        Returns:
            str: The name of the ODBC driver.

        Raises:
            RuntimeError: If no supported ODBC driver is installed.
        """
        drivers = pyodbc.drivers()
        if "ODBC Driver 18 for SQL Server" in drivers:
            return "ODBC Driver 18 for SQL Server"
        elif "ODBC Driver 17 for SQL Server" in drivers:
            return "ODBC Driver 17 for SQL Server"
        elif "SQL Server" in drivers:
            return "SQL Server"
        else:
            raise RuntimeError(
                f"No supported SQL Server ODBC drivers found. Installed: {drivers}"
            )

    def _build_connection_string(self, server: str, database: str) -> str:
        """Builds and formats the connection string to be used by sqlalchemy's engine

        Args:
            server (str): SQL server name
            database (str): SQL database name

        Returns:
            str: pyodbc connection string
        """
        driver = self._get_sql_driver()
        odbc_str = (
            f"DRIVER={{{driver}}};"
            f"SERVER={server};"
            f"DATABASE={database};"
            "Trusted_Connection=yes;"
            "TrustServerCertificate=yes;"
        )
        encoded = urllib.parse.quote_plus(odbc_str)
        return f"mssql+pyodbc:///?odbc_connect={encoded}"

    def _load_sql_file(self, filename: str) -> str:
        """Reads a SQL file from the `database/queries/` directory and returns its contents

        Args:
            filename (str): The name of the SQL file

        Returns:
            str: The raw text content of the file
        """
        file_path = self.sql_dir / filename
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()

    def query(
        self,
        sql_input: str,
        params: dict[str, object] | None = None,
        is_file: bool = False,
    ) -> pd.DataFrame:
        """Executes a read-only query and returns the result as a pandas.DataFrame

        Args:
            sql_input (str): Raw SQL text, or the name of a SQL file if `is_file=True`.
            params (dict[str, object] | None, optional): Named SQL parameters to bind to the query. Defaults to None.
            is_file (bool, optional): Whether `sql_input` refers to a file located under `database/queries/`. Defaults to False.

        Returns:
            pd.DataFrame: Query results
        """
        raw_sql = self._load_sql_file(sql_input) if is_file else sql_input
        statement = text(raw_sql)
        bind_params = params or {}

        with self.engine.connect() as connection:
            res = connection.execute(statement, bind_params)
            df = pd.DataFrame(res.fetchall(), columns=res.keys())
            return df

    def execute(
        self,
        sql_input: str,
        params: dict[str, object] | None = None,
        is_file: bool = False,
    ) -> None:
        """Execute a state-changing SQL command (INSERT, UPDATE, DELETE, etc.)

        Args:
            sql_input (str): Raw SQL text, or the name of a SQL file if `is_file=True`.
            params (dict[str, object] | None, optional): Named SQL parameters to bind to the query. Defaults to None.
            is_file (bool, optional): Whether `sql_input` refers to a file located under `database/queries/`. Defaults to False.
        """
        raw_sql = self._load_sql_file(sql_input) if is_file else sql_input
        statement = text(raw_sql)
        bind_params = params or {}

        with self.engine.begin() as connection:
            connection.execute(statement, bind_params)