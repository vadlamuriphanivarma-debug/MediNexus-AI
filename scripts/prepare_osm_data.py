"""Download genuine Bengaluru driving roads from OpenStreetMap.

Run from the project root with the project's Python environment:
    .venv\\Scripts\\python.exe scripts\\prepare_osm_data.py

The downloader retries several public Overpass instances. It never creates a
synthetic road network and only replaces the installed files after validation.
"""
from pathlib import Path
import json
import os
import sys
import time
import tempfile

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'datasets' / 'real_world'
CENTER = (12.9319, 77.6438)
DISTANCE_METERS = 5500

# A user-supplied endpoint takes precedence. The remaining endpoints are
# public Overpass API instances; availability can vary by network/region.
DEFAULT_ENDPOINTS = [
    # OSMnx appends '/interpreter' itself; configure the API base, not the endpoint.
    'https://overpass-api.de/api',
    'https://overpass.kumi.systems/api',
    'https://overpass.private.coffee/api',
]


def endpoint_list():
    custom = os.environ.get('MEDINEXUS_OVERPASS_URL', '').strip().rstrip('/')
    # Accept either an API base URL or a full /interpreter URL in user config.
    if custom.endswith('/interpreter'):
        custom = custom[:-len('/interpreter')].rstrip('/')
    return ([custom] if custom else []) + [u for u in DEFAULT_ENDPOINTS if u != custom]


def graph_to_payload(graph):
    nodes = [[str(n), float(data['y']), float(data['x'])]
             for n, data in graph.nodes(data=True)]
    edges = []
    for u, v, _key, data in graph.edges(keys=True, data=True):
        length = float(data.get('length', 0))
        seconds = float(data.get('travel_time', 0))
        if length <= 0 or seconds <= 0:
            continue
        if 'geometry' in data:
            shape = [[float(y), float(x)] for x, y in data['geometry'].coords]
        else:
            shape = [[float(graph.nodes[u]['y']), float(graph.nodes[u]['x'])],
                     [float(graph.nodes[v]['y']), float(graph.nodes[v]['x'])]]
        start = (float(graph.nodes[u]['y']), float(graph.nodes[u]['x']))
        if shape and (abs(shape[-1][0] - start[0]) + abs(shape[-1][1] - start[1])
                      < abs(shape[0][0] - start[0]) + abs(shape[0][1] - start[1])):
            shape.reverse()
        street = data.get('name', 'Unnamed road')
        if isinstance(street, list):
            street = ', '.join(street)
        edges.append([str(u), str(v), round(length, 3), round(seconds, 3), shape, str(street)])
    if len(nodes) < 50 or not edges:
        raise RuntimeError(f'OSM extract too small ({len(nodes)} nodes, {len(edges)} edges)')
    return {
        'source': 'OpenStreetMap contributors via OSMnx',
        'center': CENTER,
        'radius_m': DISTANCE_METERS,
        'nodes': nodes,
        'edges': edges,
    }


def main():
    try:
        import osmnx as ox
    except ImportError:
        print('ERROR: OSMnx is not installed in this Python environment.', file=sys.stderr)
        print('Run RETRY_OSM_ROADS.bat, or: .venv\\Scripts\\python.exe -m pip install -r requirements-osm.txt', file=sys.stderr)
        return 2

    ox.settings.use_cache = True
    ox.settings.requests_timeout = 180
    ox.settings.overpass_rate_limit = True
    ox.settings.log_console = True
    errors = []
    graph = None

    print(f'Preparing real OSM driving roads around Bengaluru {CENTER} (radius {DISTANCE_METERS} m).')
    print('Trying public OpenStreetMap Overpass servers. A stable internet connection is required.')
    print('Overpass API URLs are configured as base URLs; OSMnx adds /interpreter automatically.')
    for endpoint in endpoint_list():
        for attempt in range(1, 3):
            try:
                print(f'\nOverpass server: {endpoint} (attempt {attempt}/2)')
                ox.settings.overpass_url = endpoint
                candidate = ox.graph.graph_from_point(
                    CENTER, dist=DISTANCE_METERS, network_type='drive',
                    simplify=True, retain_all=False,
                )
                candidate = ox.routing.add_edge_speeds(candidate)
                candidate = ox.routing.add_edge_travel_times(candidate)
                payload = graph_to_payload(candidate)
                graph = candidate
                break
            except Exception as exc:
                message = f'{type(exc).__name__}: {exc}'
                errors.append(f'{endpoint} attempt {attempt}: {message}')
                print('This server attempt failed:', message, file=sys.stderr)
                if attempt == 1:
                    print('Waiting 5 seconds before retry...')
                    time.sleep(5)
        if graph is not None:
            break

    if graph is None:
        print('\nERROR: Could not retrieve genuine OSM roads from any Overpass server.', file=sys.stderr)
        for item in errors:
            print(' - ' + item, file=sys.stderr)
        print('\nPossible fixes:', file=sys.stderr)
        print('  1. Check that your internet connection has no VPN/proxy/firewall blocking Overpass.', file=sys.stderr)
        print('  2. Try a mobile hotspot or another network.', file=sys.stderr)
        print('  3. Run RETRY_OSM_ROADS.bat again later; Overpass servers can be temporarily busy.', file=sys.stderr)
        print('  4. If your network provides an Overpass endpoint, set MEDINEXUS_OVERPASS_URL and retry.', file=sys.stderr)
        print('No synthetic roads were created; existing data was left unchanged.', file=sys.stderr)
        return 1

    OUT.mkdir(parents=True, exist_ok=True)
    json_path = OUT / 'bengaluru_roads.json'
    graphml_path = OUT / 'bengaluru_roads.graphml'
    # Write temporary files first so an interrupted write cannot leave a
    # half-written dataset that the application mistakenly tries to load.
    json_tmp = OUT / 'bengaluru_roads.json.tmp'
    graphml_tmp = OUT / 'bengaluru_roads.graphml.tmp'
    try:
        json_tmp.write_text(json.dumps(payload, separators=(',', ':')), encoding='utf-8')
        ox.io.save_graphml(graph, filepath=graphml_tmp)
        json_tmp.replace(json_path)
        graphml_tmp.replace(graphml_path)
    except Exception:
        for path in (json_tmp, graphml_tmp):
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
        raise

    print(f'\nSUCCESS: Installed {len(payload["nodes"])} genuine OSM road nodes and {len(payload["edges"])} directed edges.')
    print('Saved:', json_path)
    print('Saved:', graphml_path)
    print('Next: close/restart the MediNexus backend. The dashboard should report OPENSTREETMAP_OSMNX.')
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print('\nCancelled. Existing road data was not changed.', file=sys.stderr)
        raise SystemExit(130)
    except Exception as exc:
        print(f'ERROR: OSM installation failed: {type(exc).__name__}: {exc}', file=sys.stderr)
        print('Existing road data was not changed. Check the network and retry.', file=sys.stderr)
        raise SystemExit(1)
