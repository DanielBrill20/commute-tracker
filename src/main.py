import json
import os
import sqlite3
from datetime import datetime, time
from pathlib import Path
from typing import Any, Dict
from zoneinfo import ZoneInfo

import requests
from dotenv import find_dotenv, load_dotenv

REQUIRED_ENVS = ('API_KEY', 'HOME_ADDRESS', 'WORK_ADDRESS')
URL = 'https://routes.googleapis.com/directions/v2:computeRoutes'
COMMUTE_TIMEZONE = ZoneInfo("America/New_York")
TO_WORK_START_HOUR = 6
TO_WORK_END_HOUR = 14
TO_HOME_START_HOUR = 11
TO_HOME_END_HOUR = 19
MINUTES_MARGIN = 10
REPO_ROOT = Path(__file__).resolve().parent.parent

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
    
    with open('requests_template.json', 'r') as f:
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

def create_commutes_table(con: sqlite3.Connection) -> None:
    cur = con.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS commutes (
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

def insert_commute(
    con: sqlite3.Connection,
    observed_at_epoch: int,
    direction: str,
    origin: str,
    destination: str,
    duration_seconds: int,
    status_code: int
) -> None:
    cur = con.cursor()
    cur.execute(
        """
        INSERT INTO commutes (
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
            observed_at_epoch, direction, origin,
            destination, duration_seconds, status_code
        )
    )

def extract_duration(response: requests.Response) -> int:
    return int(response.json()['routes'][0]['duration'][:-1])

def request_route(con: sqlite3.Connection) -> None:
    req_data = build_headers_and_payload()

    current_datetime = datetime.now(tz=COMMUTE_TIMEZONE)
    current_time = current_datetime.time()
    observed_at_epoch = int(current_datetime.timestamp())

    if (time(hour=TO_WORK_START_HOUR)
            <= current_time
            < time(hour=TO_WORK_END_HOUR, minute=MINUTES_MARGIN)):
        response = requests.post(
            url=URL,
            headers=req_data['headers'],
            json=req_data['to_work']
        )
        response.raise_for_status()
        insert_commute(
            con=con,
            observed_at_epoch=observed_at_epoch,
            direction='TO_WORK',
            origin=req_data['to_work']['origin']['address'],
            destination=req_data['to_work']['destination']['address'],
            duration_seconds=extract_duration(response),
            status_code=response.status_code
        )

    if (time(hour=TO_HOME_START_HOUR)
            <= current_time
            < time(hour=TO_HOME_END_HOUR, minute=MINUTES_MARGIN)):
        response = requests.post(
            url=URL,
            headers=req_data['headers'],
            json=req_data['to_home']
        )
        insert_commute(
            con=con,
            observed_at_epoch=observed_at_epoch,
            direction='TO_HOME',
            origin=req_data['to_home']['origin']['address'],
            destination=req_data['to_home']['destination']['address'],
            duration_seconds=extract_duration(response),
            status_code=response.status_code
        )

    con.commit()

def main():
    con = get_database_connection()
    create_commutes_table(con)
    request_route(con)
    con.close()

if __name__ == '__main__':
    main()
