from pathlib import Path
import ansible_runner, tempfile, json

BASE_DIR = Path(__file__).resolve().parents[2]
ANSIBLE_DIR = BASE_DIR / 'ansible'

def run_playbook(
    playbook: str,
    inventory: str
) -> dict:
    server_results = {}
    server_output = {}

    def handle_event(event: dict) -> bool:
        event_name = event.get('event')
        event_data = event.get('event_data') or {}

        if event_name in (
                'runner_on_ok',
                'runner_on_failed',
                'runner_on_unreachable',
                'runner_on_skipped'
        ):
            host = event_data.get('host')
            task = event_data.get('task', 'Unknown task')
            result = event_data.get('res') or {}

            if host not in server_output:
                server_output[host] = {
                    'stdout': [],
                    'stderr': []
                }

            output = json.dumps(
                result,
                ensure_ascii=False,
                default=str
            )

            message = f'Task: {task}\n{output}'

            if event_name in (
                    'runner_on_failed',
                    'runner_on_unreachable'
            ):
                server_output[host]['stderr'].append(message)
            else:
                server_output[host]['stdout'].append(message)

        if event_name == 'playbook_on_stats':
            processed = event_data.get('processed', {})

            for host in processed:
                ok = event_data.get('ok', {}).get(host, 0)
                changed = event_data.get('changed', {}).get(host, 0)
                failures = event_data.get('failures', {}).get(host, 0)
                unreachable = event_data.get('dark', {}).get(host, 0)
                skipped = event_data.get('skipped', {}).get(host, 0)

                if unreachable > 0:
                    status = 'unreachable'
                elif failures > 0:
                    status = 'failed'
                else:
                    status = 'success'

                server_results[host] = {
                    'status': status,
                    'ok': ok,
                    'changed': changed,
                    'failures': failures,
                    'unreachable': unreachable,
                    'skipped': skipped,
                    'stdout': '\n\n'.join(
                        server_output.get(host, {}).get('stdout', [])
                    ),
                    'stderr': '\n\n'.join(
                        server_output.get(host, {}).get('stderr', [])
                    )
                }

        return True

    result = ansible_runner.run(
        private_data_dir=str(ANSIBLE_DIR),
        playbook=playbook,
        inventory=inventory,
        event_handler=handle_event,
        envvars={
            'ANSIBLE_CONFIG': str(ANSIBLE_DIR / 'ansible.cfg')
        },
        quiet=True
    )

    return {
        'status': result.status,
        'rc': result.rc,
        'servers': server_results
    }

def build_inventory(servers: list) -> str:
    inventory_dir = ANSIBLE_DIR / 'inventory' / 'generated'
    inventory_dir.mkdir(parents=True, exist_ok=True)

    inventory_content = [
        '[docflow_servers]'
    ]

    for server in servers:
        hostname = getattr(server, 'hostname', None)
        host = hostname or server.ip_address.split('/')[0].strip()

        inventory_content.append(
            f'{server.hostname} ansible_host={host}'
        )

    inventory_content.extend([
        '',
        '[docflow_servers:vars]',
        'ansible_connection=ssh',
        'ansible_user=ansible',
        'ansible_ssh_private_key_file=/root/.ssh/id_ed25519',
        'ansible_python_interpreter=/usr/bin/python3'
    ])

    with tempfile.NamedTemporaryFile(
        mode='w',
        encoding='utf-8',
        suffix='.ini',
        prefix='job-',
        dir=inventory_dir,
        delete=False
    ) as inventory_file:
        inventory_file.write('\n'.join(inventory_content))

    return inventory_file.name




if __name__ == '__main__':
    from types import SimpleNamespace

    servers = [
        SimpleNamespace(hostname='test-01', ip_address='test-01'),
        SimpleNamespace(hostname='test-03', ip_address='test-03')
    ]

    inventory = build_inventory(servers)

    playbook = ANSIBLE_DIR / 'project' / 'playbooks' / 'ping.yml'

    try:
        result = run_playbook(
            playbook=str(playbook),
            inventory=inventory
        )

        from pprint import pprint
        pprint(result)

    finally:
        Path(inventory).unlink(missing_ok=True)

