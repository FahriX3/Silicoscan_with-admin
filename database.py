import aiomysql
import json
import config
from datetime import datetime

class DatabaseManager:
    """Manages MySQL database connections and operations."""

    def __init__(self):
        self.pool = None

    async def get_pool(self):
        if not self.pool:
            self.pool = await aiomysql.create_pool(
                host=config.DB_HOST,
                port=config.DB_PORT,
                user=config.DB_USER,
                password=config.DB_PASSWORD,
                db=config.DB_NAME,
                autocommit=True
            )
        return self.pool

    async def init_db(self):
        """Initializes database tables."""
        try:
            # Connect without DB to create it if it doesn't exist
            conn = await aiomysql.connect(
                host=config.DB_HOST,
                port=config.DB_PORT,
                user=config.DB_USER,
                password=config.DB_PASSWORD,
                autocommit=True
            )
            async with conn.cursor() as cur:
                await cur.execute(f"CREATE DATABASE IF NOT EXISTS {config.DB_NAME}")
            conn.close()

            pool = await self.get_pool()
            async with pool.acquire() as conn:
                async with conn.cursor() as cur:
                    await cur.execute('''
                        CREATE TABLE IF NOT EXISTS analyses (
                            id VARCHAR(255) PRIMARY KEY,
                            timestamp DATETIME,
                            model_type VARCHAR(50),
                            is_normal TINYINT(1),
                            num_detections INT,
                            total_time_ms INT,
                            image_raw_path TEXT,
                            image_annotated_path TEXT,
                            image_size VARCHAR(100)
                        )
                    ''')

                    await cur.execute('''
                        CREATE TABLE IF NOT EXISTS detections (
                            id INT AUTO_INCREMENT PRIMARY KEY,
                            analysis_id VARCHAR(255),
                            class_id INT,
                            class_name VARCHAR(100),
                            class_label VARCHAR(100),
                            confidence FLOAT,
                            bbox TEXT,
                            FOREIGN KEY(analysis_id) REFERENCES analyses(id)
                        )
                    ''')
                    
                    await cur.execute('''
                        CREATE TABLE IF NOT EXISTS visits (
                            id INT AUTO_INCREMENT PRIMARY KEY,
                            timestamp DATETIME,
                            ip_address VARCHAR(100),
                            endpoint VARCHAR(255)
                        )
                    ''')
            print(f"  [DB] MySQL database initialized at {config.DB_HOST}:{config.DB_PORT}")
        except Exception as e:
            print(f"  [DB_ERROR] Failed to initialize MySQL: {e}")

    async def record_visit(self, ip_address: str, endpoint: str):
        """Records a page visit."""
        pool = await self.get_pool()
        async with pool.acquire() as conn:
            async with conn.cursor() as cur:
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                await cur.execute('''
                    INSERT INTO visits (timestamp, ip_address, endpoint)
                    VALUES (%s, %s, %s)
                ''', (timestamp, ip_address, endpoint))

    async def insert_analysis(self, analysis_id, model_type, is_normal, num_detections, total_time_ms, raw_path, annotated_path, image_size):
        """Inserts a new analysis record."""
        pool = await self.get_pool()
        async with pool.acquire() as conn:
            async with conn.cursor() as cur:
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                await cur.execute('''
                    INSERT INTO analyses (id, timestamp, model_type, is_normal, num_detections, total_time_ms, image_raw_path, image_annotated_path, image_size)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ''', (analysis_id, timestamp, model_type, int(is_normal), num_detections, total_time_ms, raw_path, annotated_path, image_size))

    async def insert_detections(self, analysis_id, detections):
        """Inserts multiple detection records for an analysis."""
        if not detections:
            return
            
        pool = await self.get_pool()
        async with pool.acquire() as conn:
            async with conn.cursor() as cur:
                for det in detections:
                    bbox_json = json.dumps(det.get("bbox", []))
                    await cur.execute('''
                        INSERT INTO detections (analysis_id, class_id, class_name, class_label, confidence, bbox)
                        VALUES (%s, %s, %s, %s, %s, %s)
                    ''', (
                        analysis_id,
                        det.get("class_id"),
                        det.get("class_name"),
                        det.get("class_label"),
                        det.get("confidence"),
                        bbox_json
                    ))

db_manager = DatabaseManager()
