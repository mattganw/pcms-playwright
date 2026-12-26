"""
SharePoint
----------------
Connect to SharePoint lists and query using SQL statements.

Usage Example (w/o context manager):
------------------------------------
    from integrations.sharepoint import SharePoint

    sp = SharePoint(
        sp_url="https://suffolkda.sharepoint.com/sites/ISMUInitiatives"
    )

    df = sp.query_to_dataframe(
        list_name="BillTracker",
        sql_input="SELECT * FROM BillTracker;",
        imex=1
    )

    print(df)

Usage Example (w/ context manager):
------------------------------------
    from integrations.sharepoint import SharePoint

    with SharePoint("https://suffolkda.sharepoint.com/sites/ISMUInitiatives") as sp:
        df = sp.query_to_dataframe(
            list_name="BillTracker",
            sql_input="SELECT * FROM BillTracker;",
            imex=1
        )
        print(df)

Query Files:
------------
SharePoint SQL statements may optionally be stored inside:

    integrations/queries/

Notes:
------
- The ACE OLEDB provider must be installed on the host machine for this
  class to function.
- Use context manager when possible

IMEX (Import/Export mode):
- 0 → Import
- 1 → Export (use for read)
- 2 → Linked mode (use for read/write)
"""

import pythoncom
import pandas as pd
import win32com.client as win
from datetime import datetime
from pathlib import Path

class SharePoint:
    """
    Provides SQL-like access to SharePoint lists using an ADODB connection.
    """
    def __init__(self, sp_url: str):
        """Initialize COM, connection cache, and query directory.

        Args:
            sp_url (str): Base URL of the SharePoint site.
        """
        pythoncom.CoInitialize()
        self.sp_url = sp_url
        self.sql_dir = (Path(__file__).parent / "queries").resolve()
        self._connections: dict[str, object] = {}

    def get_connection(self, list_name: str, imex: int = 1):
        """Create or retrieve a cached connection

        Args:
            list_name (str): The name of the SharePoint list
            imex (int, optional): Import/export mode. Defaults to 1.

        Returns:
            win.Dispatch: An active ADODB connection object
        """
        cache_key = f"{list_name}_{imex}"

        if cache_key not in self._connections:
            conn = win.Dispatch("ADODB.Connection")
            connection_string = (
                f"Provider=Microsoft.ACE.OLEDB.12.0;WSS;"
                f"IMEX={imex};RetrieveIds=Yes;"
                f"DATABASE={self.sp_url};LIST={list_name};"
            )
            conn.Open(connection_string)
            self._connections[cache_key] = conn

        return self._connections[cache_key]

    def query_to_dataframe(
        self,
        list_name: str,
        sql_input: str,
        imex: int = 1,
    ) -> pd.DataFrame:
        """Executes a SQL query against a SharePoint list and returns the results as a Pandas DataFrame.

        Args:
            list_name (str): The name of the SharePoint list
            sql_input (str): The SQL query to execute
            imex (int, optional): IMEX mode for the connection. Defaults to 1.

        Returns:
            pd.DataFrame: Query results.
        """
        conn = self.get_connection(list_name=list_name, imex=imex)

        rs = win.Dispatch("ADODB.Recordset")
        rs = conn.Execute(sql_input)[0]

        lst_cols = [rs.Fields(i).Name for i in range(rs.Fields.Count)]
        lst_rows = []

        if rs.RecordCount > 0:
            rs.MoveFirst()

        while not rs.EOF:
            row = [
                str(rs.Fields(i).Value).split("+")[0]
                if isinstance(rs.Fields(i).Value, datetime)
                else rs.Fields(i).Value
                for i in range(rs.Fields.Count)
            ]
            lst_rows.append(row)
            rs.MoveNext()

        return pd.DataFrame(lst_rows, columns=lst_cols)

    def __enter__(self):
        """Support usage as a context manager."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def close(self):
        """Explicitly closes all active ADODB handles and uninitializes COM."""
        for conn in self._connections.values():
            try:
                conn.Close()
            except Exception:
                pass
        self._connections.clear()

        # Uninitialize thread only if initialized
        try:
            pythoncom.CoUninitialize()
        except Exception:
            pass

    def __del__(self):
        self.close()