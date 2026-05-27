import os
import ssl
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

raw_url = os.environ["DATABASE_URL"]
# DO injects "postgresql://...?sslmode=require". asyncpg needs the +asyncpg
# driver and does NOT understand the sslmode query param — extract it.
if raw_url.startswith("postgres://"):
    raw_url = "postgresql+asyncpg://" + raw_url[len("postgres://"):]
elif raw_url.startswith("postgresql://"):
    raw_url = "postgresql+asyncpg://" + raw_url[len("postgresql://"):]

parsed = urlparse(raw_url)
query_params = dict(parse_qsl(parsed.query))
sslmode = query_params.pop("sslmode", None)
DATABASE_URL = urlunparse(parsed._replace(query=urlencode(query_params)))

# DO Managed Postgres uses a self-signed CA; encrypt but skip chain verify
# for the demo (production should bundle DO's CA + CERT_REQUIRED).
if sslmode == "disable":
    connect_args = {}
else:
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    connect_args = {"ssl": ctx}

engine = create_async_engine(
    DATABASE_URL, echo=False, future=True, connect_args=connect_args
)

# expire_on_commit=False so attributes stay populated after commit() — the
# worker reads job.input AFTER committing the "processing" state, and the
# default expire-on-commit would trigger a lazy sync reload (MissingGreenlet)
# in async context.
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)
