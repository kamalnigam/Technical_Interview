"""Offline IPv4 capacity and route-selection exercise. Python 3.9+."""
from ipaddress import ip_address, ip_network
from math import ceil


def zone_demand(fleet, survivors, surge_percent, fixed, connections):
    """Even placement, one address per worker, one shared upstream destination."""
    if fleet <= 0 or survivors <= 0 or min(surge_percent, fixed, connections) < 0:
        raise ValueError("Invalid planning inputs")
    active = ceil(fleet / survivors)
    workers = active + ceil(active * surge_percent / 100)
    return workers, workers + fixed, workers * connections


def allocate(parent, prefix, zones, demand, reserved=5):
    """Use standard AWS IPv4 subnet reservations in this example."""
    network = ip_network(parent)
    if network.version != 4 or not network.prefixlen <= prefix <= 32:
        raise ValueError("Invalid IPv4 subdivision")
    if not 0 < zones <= 2 ** (prefix - network.prefixlen):
        raise ValueError("Insufficient subnets")
    if min(demand, reserved) < 0:
        raise ValueError("Negative demand or reservation")
    subnets = network.subnets(new_prefix=prefix)
    return [(str(net), net.num_addresses - reserved - demand)
            for net in (next(subnets) for _ in range(zones))]


def select_route(address, routes):
    """Assume a single routing table with a unique target for each prefix."""
    ip = ip_address(address)
    matches = [(ip_network(cidr), target) for cidr, target in routes.items()
               if ip in ip_network(cidr)]
    if not matches:
        return None
    return max(matches, key=lambda item: item[0].prefixlen)[1]


if __name__ == "__main__":
    for survivors, surge in [(3, 0), (2, 0), (2, 25)]:
        workers, demand, flows = zone_demand(3600, survivors, surge, 100, 30)
        print(survivors, "zones", surge, "% surge:", workers, "workers,",
              demand, "addresses,", flows, "possible flows per zone")
    for prefix in (21, 20):
        print("Address headroom:", allocate("10.64.0.0/18", prefix, 3, demand))
    routes = {"0.0.0.0/0": "egress", "10.64.0.0/18": "regional",
              "10.64.16.0/20": "zone B"}
    for address in ("10.64.17.9", "10.64.32.1", "192.0.2.10"):
        print(address, select_route(address, routes))
