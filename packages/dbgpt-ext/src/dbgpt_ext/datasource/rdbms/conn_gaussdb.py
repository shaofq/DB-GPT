"""GaussDB connector."""

import logging
from dataclasses import dataclass
from typing import Any, Optional, Type, cast
from urllib.parse import quote
from urllib.parse import quote_plus as urlquote

from dbgpt.core.awel.flow import (
    TAGS_ORDER_HIGH,
    ResourceCategory,
    auto_register_resource,
)
from dbgpt.util.i18n_utils import _

from .conn_postgresql import PostgreSQLConnector, PostgreSQLParameters

logger = logging.getLogger(__name__)


@auto_register_resource(
    label=_("GaussDB datasource"),
    category=ResourceCategory.DATABASE,
    tags={"order": TAGS_ORDER_HIGH},
    description=_(
        "A scalable,enterprise-grade relational database with distributed architecture."
    ),
)
@dataclass
class GaussDBParameters(PostgreSQLParameters):
    """GaussDB connection parameters."""

    __type__ = "gaussdb"

    def create_connector(self) -> "GaussDBConnector":
        """Create GaussDB connector."""
        return GaussDBConnector.from_parameters(self)


class GaussDBConnector(PostgreSQLConnector):
    """GaussDB connector.

    GaussDB speaks the PostgreSQL wire protocol, so the metadata queries of
    :class:`PostgreSQLConnector` are reused as is.
    """

    db_type = "gaussdb"
    db_dialect = "gaussdb"

    @classmethod
    def param_class(cls) -> Type[GaussDBParameters]:
        """Return the parameter class."""
        return GaussDBParameters

    @classmethod
    def from_uri_db(
        cls,
        host: str,
        port: int,
        user: str,
        pwd: str,
        db_name: str,
        engine_args: Optional[dict] = None,
        **kwargs: Any,
    ) -> "GaussDBConnector":
        """Create a new GaussDBConnector from host, port, user, pwd, db_name."""
        db_url: str = (
            f"{cls.driver}://{quote(user)}:{urlquote(pwd)}@{host}:{str(port)}/{db_name}"
        )
        from sqlalchemy.dialects.postgresql.base import PGDialect

        # GaussDB does not report a version SQLAlchemy can parse, pin a
        # PostgreSQL compatible one.
        PGDialect._get_server_version_info = lambda *args: (7, 0)
        return cast(GaussDBConnector, cls.from_uri(db_url, engine_args, **kwargs))
