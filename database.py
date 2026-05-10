import asyncpg
import logging
from config import DB_URL

logger = logging.getLogger(__name__)

async def create_pool():
    try:
        pool = await asyncpg.create_pool(DB_URL)
        return pool
    except Exception as e:
        logger.error(f"Error creating DB pool: {e}")
        return None

async def init_db(pool):
    async with pool.acquire() as conn:
        # Create concerts table
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS concerts (
                id SERIAL PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                description TEXT,
                photo_file_id VARCHAR(255),
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Create seats table
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS seats (
                id SERIAL PRIMARY KEY,
                row_num INTEGER NOT NULL,
                seat_num INTEGER NOT NULL,
                price NUMERIC NOT NULL,
                status VARCHAR(50) DEFAULT 'bo''sh', -- bo'sh or bron
                UNIQUE (row_num, seat_num)
            )
        ''')

        # Create bronlar (bookings) table
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS bronlar (
                id SERIAL PRIMARY KEY,
                qr_token VARCHAR(255) UNIQUE NOT NULL,
                user_name VARCHAR(255) NOT NULL,
                seat_id INTEGER REFERENCES seats(id) ON DELETE CASCADE,
                status VARCHAR(50) DEFAULT 'sotilgan', -- sotilgan or kirgan
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                kirish_vaqti TIMESTAMP,
                admin_id BIGINT
            )
        ''')
        logger.info("Database initialized with modern schema.")

# Context manager-like or explicit connection pass pattern will be used in bot
