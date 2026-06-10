import os
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.checkpoint.serde.encrypted import EncryptedSerializer
from psycopg_pool import ConnectionPool
import psycopg


class CheckpointerManager:
    """Singleton quản lý checkpointer"""
    
    _instance = None
    _checkpointer = None
    _pool = None
    
    #// New
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    @classmethod
    #// Gọi 1 lần khi server start
    def initialize(cls):
        if cls._checkpointer is not None:
            print("⚠️ Checkpointer already initialized")
            return cls._checkpointer
        
        print("🔧 Initializing checkpointer...")
        
        database_url = os.environ.get("AGENT_DB_URL", "")
        aes_key_hex = os.getenv("LANGCHAIN_AES_KEY", "")
        if aes_key_hex:
            serde = EncryptedSerializer.from_pycryptodome_aes(key=bytes.fromhex(aes_key_hex))
            print("🔐 Checkpointer: encrypted serde")
        else:
            serde = None
            print("⚠️  Checkpointer: no AES key — unencrypted")
        
        cls._pool = ConnectionPool(
            conninfo=database_url,
            min_size=1,
            max_size=2,
            kwargs={"autocommit": True},
            open=False
        )
        cls._pool.open()
        cls._checkpointer = PostgresSaver(cls._pool, serde=serde)
        
        try:
            with cls._pool.connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        SELECT EXISTS (
                            SELECT FROM information_schema.tables 
                            WHERE table_schema = 'public' 
                            AND table_name = 'checkpoint_migrations'
                        );
                    """)
                    exists = cur.fetchone()[0]
            
            if not exists:
                cls._checkpointer.setup()
                print("✅ Checkpointer setup completed")
            else:
                print("✅ Checkpointer already set up")
        
        except psycopg.errors.UniqueViolation as e:
            if "checkpoint_migrations" in str(e):
                print("✅ Checkpointer race condition resolved")
            else:
                raise
        
        return cls._checkpointer
    
    @classmethod
    #// Get Checkpointer
    def get_checkpointer(cls):
        if cls._checkpointer is None:
            raise RuntimeError("Checkpointer not initialized")
        return cls._checkpointer
    
    @classmethod
    #// Close
    def close(cls):
        if cls._pool:
            cls._pool.close()
            print("✅ Checkpointer closed")
