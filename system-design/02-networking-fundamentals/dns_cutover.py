"""Offline, demand-driven DNS cutover model. All times in integer seconds."""
def simulate(resolver_expiry=55, app_ttl=30, pool_life=45, until=180,
             cached="old"):
    """Authority serves new from t=0. One successful persistent connection at a time.
    A negative answer is represented by 'absent'. Failed clients retry each second.
    """
    if min(resolver_expiry, app_ttl, until) < 0 or pool_life <= 0:
        raise ValueError("Invalid duration")
    if cached not in ("old", "absent"):
        raise ValueError("Unknown cached state")
    app_until = pool_until = 0
    events = []
    for t in range(until + 1):
        if t < pool_until:
            continue
        if t >= app_until:
            answer = cached if t < resolver_expiry else "new"
            app_until = t + app_ttl
            events.append((t, "resolve", answer))
        if answer == "absent":
            continue
        events.append((t, "connect", answer))
        if answer == "new":
            return t, events
        pool_until = t + pool_life
    return None, events


if __name__ == "__main__":
    for name, args in [
        ("baseline", {}),
        ("no app cache", dict(app_ttl=0)),
        ("short connections", dict(pool_life=15)),
        ("preconditioned TTL", dict(resolver_expiry=5)),
        ("long pool", dict(pool_life=300)),
        ("negative cache", dict(cached="absent", resolver_expiry=40, app_ttl=15)),
    ]:
        first, events = simulate(**args)
        print(name, "first new connection:", first, events)
