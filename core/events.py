"""События логика -> UI: словари в потокобезопасную очередь."""


def post(events, kind, **kw):
    data = {"kind": kind}
    data.update(kw)
    events.put(data)
