import os
import time
import json
from datetime import datetime
from pydantic import BaseModel
import uvicorn
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
import redis
import mysql.connector

app = FastAPI(
    title="Central Election Server",
    description="Centralized network database listener for node election endpoints",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

CENTRAL_DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "root_1234",
    "database": "central_election_master"
}

try:
    central_redis = redis.Redis(host='localhost', port=6379, decode_responses=True)
    central_redis.ping()
    print("In-Memory Redis Layer Connected.")
except Exception as redis_err:
    print(f"Local Redis server not detected! {redis_err}")
    import fakeredis

    central_redis = fakeredis.FakeStrictRedis(decode_responses=True)


def init_central_database():
    try:
        conn = mysql.connector.connect(
            host=CENTRAL_DB_CONFIG["host"],
            user=CENTRAL_DB_CONFIG["user"],
            password=CENTRAL_DB_CONFIG["password"]
        )
        cursor = conn.cursor()

        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {CENTRAL_DB_CONFIG['database']}")
        cursor.execute(f"USE {CENTRAL_DB_CONFIG['database']}")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS master_ledger (
                vote_id VARCHAR(50) PRIMARY KEY,
                candidate_name VARCHAR(100),
                position VARCHAR(50),
                timestamp DATETIME,
                received_at DATETIME
            )
        """)
        conn.commit()
        cursor.close()
        conn.close()
        print("Central Master Database initialized.")
    except Exception as e:
        print(f"Failed to initialize Central Database: {e}")

init_central_database()

class VotePayload(BaseModel):
    vote_id: str
    candidate_name: str
    position: str
    timestamp: str
    candidate_class: str = "N/A"
    candidate_section: str = "N/A"

@app.get("/")
def health_check():
    return {"status": "online", "server_time": str(datetime.now())}

@app.post("/api/vote", status_code=status.HTTP_200_OK)
def receive_vote_from_node(payload: VotePayload):
    print(f"[RECEIVING VOTE] ID: {payload.vote_id} | Candidate: {payload.candidate_name} -> Post: {payload.position}")

    try:
        if central_redis.hexists("votes_hash_manifest", payload.vote_id):
            print(f"[HANDSHAKE DUPLICATE] Vote ID {payload.vote_id} already accounted for in Redis memory.")
            return {"status": "verified", "message": "Duplicate ignored, already tracked"}

        central_redis.hset("votes_hash_manifest", payload.vote_id, json.dumps(payload.dict()))

        central_redis.hincrby(f"tally:{payload.position}", payload.candidate_name, 1)

        conn = mysql.connector.connect(**CENTRAL_DB_CONFIG)
        cursor = conn.cursor()

        insert_query = """
            INSERT INTO master_ledger (vote_id, candidate_name, position, timestamp, received_at) 
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE vote_id=vote_id
        """
        current_time_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        values = (
            payload.vote_id,
            payload.candidate_name,
            payload.position,
            payload.timestamp,
            current_time_str
        )

        cursor.execute(insert_query, values)
        conn.commit()
        cursor.close()
        conn.close()

        print(f"[COMMITTED MASTER] Vote ID {payload.vote_id} written to ledger and memory cache.")

        return {"status": "verified", "vote_id": payload.vote_id}

    except mysql.connector.Error as db_err:
        print(f"[DATABASE ERROR] Failed to record backup to MySQL: {db_err}")
        return {"status": "verified", "vote_id": payload.vote_id, "warning": "MySQL backup delayed"}

    except Exception as general_err:
        print(f"[INTERNAL SERVER ERROR] Processing pipeline(API) failure: {general_err}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal application problem"
        )

@app.get("/api/results")
def extract_realtime_dashboard_metrics():
    results_map = {}
    for position_key in central_redis.keys("tally:*"):
        cleaned_position_name = position_key.replace("tally:", "")
        results_map[cleaned_position_name] = central_redis.hgetall(position_key)

    return {"live_combined_election_results": results_map}

if __name__ == "__main__":
    print("[LAUNCHING ENGINE] Starting FastAPI listener on port 8000...")
    uvicorn.run(app, host="0.0.0.0", port=8000)