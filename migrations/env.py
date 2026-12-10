from alembic import context
from app.storage import metadata, make_engine, default_url

config = context.config
url = config.attributes.get("database_url") or default_url()
engine = make_engine(url)
try:
    with engine.connect() as connection:
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        context.configure(connection=connection, target_metadata=metadata)
        try:
            context.run_migrations()
            connection.commit()
        except BaseException:
            connection.rollback()
            raise
finally:
    engine.dispose()
