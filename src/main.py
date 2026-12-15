import os
from dotenv import find_dotenv, load_dotenv
import requests
import json
from typing import Dict, Any

def load_envs() -> Dict[str, str]:
    REQUIRED_ENVS = ('API_KEY', 'HOME_ADDRESS', 'WORK_ADDRESS')
    env_path = find_dotenv()
    if not env_path:
        raise FileNotFoundError('.env file not found.')
    load_dotenv(env_path)
    envs = dict()
    for env in REQUIRED_ENVS:
        envs[env] = os.getenv(env)
        if not env:
            raise EnvironmentError(f'Missing required environment variable: {env}')
    return envs

def build_headers_and_payload() -> Dict[str, Dict[Any, Any]]:
    envs = load_envs()
    headers = {'Content-Type':'application/json', 'X-Goog-Api-Key':envs['API_KEY'], 'X-Goog-FieldMask':'routes.duration'}
    with open('requests.json', 'r') as f:
        data = json.load(f)
    to_work_req = data['toWork']
    to_home_req = data['toHome']
    to_work_req['origin']['address'] = envs['HOME_ADDRESS']
    to_work_req['destination']['address'] = envs['WORK_ADDRESS']
    to_home_req['origin']['address'] = envs['WORK_ADDRESS']
    to_home_req['destination']['address'] = envs['HOME_ADDRESS']
    return {'headers': headers, 'to_work':to_work_req, 'to_home':to_home_req}
    
def request_route():
    URL = 'https://routes.googleapis.com/directions/v2:computeRoutes'
    data = build_headers_and_payload()
    r = requests.post(url=URL, headers=data['headers'], data=json.dumps(data['to_work']))
    print(r.text)
    r =requests.post(url=URL, headers=data['headers'], data=json.dumps(data['to_home']))
    print(r.text)

def main():
    request_route()

if __name__ == '__main__':
    main()
