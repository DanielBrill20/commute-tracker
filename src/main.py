import json
import os
import sqlite3
from datetime import datetime, time
from enum import Enum
from pathlib import Path
from typing import Any, Dict
from zoneinfo import ZoneInfo

import requests
from dotenv import find_dotenv, load_dotenv

REQUIRED_ENVS = ('API_KEY', 'HOME_ADDRESS', 'WORK_ADDRESS')
URL = 'https://routes.googleapis.com/directions/v2:computeRoutes'
ROUTE_TIMEZONE = ZoneInfo("America/New_York")
TO_WORK_START_HOUR = 6
TO_WORK_END_HOUR = 14
TO_HOME_START_HOUR = 11
TO_HOME_END_HOUR = 19
MINUTES_MARGIN = 10
REPO_ROOT = Path(__file__).resolve().parent.parent

class Direction(Enum):
    TO_WORK = 'to_work'
    TO_HOME = 'to_home'

def load_envs() -> Dict[str, str]:
    env_path = find_dotenv()
    if not env_path:
        raise FileNotFoundError('.env file not found.')
    load_dotenv(env_path)

    envs = {}
    for env in REQUIRED_ENVS:
        envs[env] = os.getenv(env)
        if not envs[env]:
            raise EnvironmentError(
                f'Missing required environment variable: {env}')
    return envs

def build_headers_and_payload() -> Dict[str, Dict[Any, Any]]:
    envs = load_envs()
    headers = {
        'Content-Type': 'application/json',
        'X-Goog-Api-Key': envs['API_KEY'],
        'X-Goog-FieldMask': 'routes.duration'
    }
    
    with open(f"{REPO_ROOT}/src/requests_template.json", 'r') as f:
        data = json.load(f)
    to_work_req = data['toWork']
    to_home_req = data['toHome']
    to_work_req['origin']['address'] = envs['HOME_ADDRESS']
    to_work_req['destination']['address'] = envs['WORK_ADDRESS']
    to_home_req['origin']['address'] = envs['WORK_ADDRESS']
    to_home_req['destination']['address'] = envs['HOME_ADDRESS']

    return {'headers': headers, 'to_work': to_work_req, 'to_home': to_home_req}

def get_database_connection() -> sqlite3.Connection:
    Path(f"{REPO_ROOT}/data").mkdir(exist_ok=True)
    return sqlite3.connect(f"{REPO_ROOT}/data/database.db")

def create_routes_table(cur: sqlite3.Cursor) -> None:
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS routes (
            id                  INTEGER PRIMARY KEY,
            observed_at_epoch   INTEGER NOT NULL,
            direction           TEXT NOT NULL,
            origin              TEXT NOT NULL,
            destination         TEXT NOT NULL,
            duration_seconds    INTEGER,
            status_code         INTEGER
        )
        """
    )

def extract_duration(response: requests.Response) -> int:
    return int(response.json()['routes'][0]['duration'][:-1])

def request_and_insert_route(
    req_data: Dict[str, Dict[Any, Any]],
    direction: Direction,
    cur: sqlite3.Cursor
) -> None:
    try:
        response = requests.post(
            url=URL,
            headers=req_data['headers'],
            json=req_data[direction.value],
            timeout=15
        )
        response.raise_for_status()
        duration_seconds=extract_duration(response)
        status_code=response.status_code
    except requests.RequestException as e:
        duration_seconds=None
        status_code=e.response.status_code if e.response else None

    cur.execute(
        """
        INSERT INTO routes (
            observed_at_epoch,
            direction,
            origin,
            destination,
            duration_seconds,
            status_code
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            int(datetime.now(tz=ROUTE_TIMEZONE).timestamp()),
            direction.value,
            req_data[direction.value]['origin']['address'],
            req_data[direction.value]['destination']['address'],
            duration_seconds,
            status_code
        )
    )

def main():
    con = get_database_connection()
    cur = con.cursor()

    create_routes_table(cur)

    req_data = build_headers_and_payload()

    current_time = datetime.now(tz=ROUTE_TIMEZONE).time()
    if (time(hour=TO_WORK_START_HOUR)
            <= current_time
            < time(hour=TO_WORK_END_HOUR, minute=MINUTES_MARGIN)):
        request_and_insert_route(
            req_data=req_data,
            direction=Direction.TO_WORK,
            cur=cur
            )
    if (time(hour=TO_HOME_START_HOUR)
            <= current_time
            < time(hour=TO_HOME_END_HOUR, minute=MINUTES_MARGIN)):
        request_and_insert_route(
            req_data=req_data,
            direction=Direction.TO_HOME,
            cur=cur
        )

    con.commit()
    con.close()

if __name__ == '__main__':
    main()
