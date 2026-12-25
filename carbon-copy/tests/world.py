from engine.demo import World, small_market  # noqa: F401


def at(file, now):
    """The same page, opened at another time."""
    text = file.read_text(encoding="utf-8")
    clock = f"<script>{{ const R = Date, at = R.parse('{now.isoformat()}'); Date = class extends R {{ constructor(...a) {{ if (a.length) super(...a); else super(at); }} static now() {{ return at; }} }}; }}</script>"
    f = file.with_name("later.html")
    f.write_text(text.replace("<head>", "<head>" + clock, 1), encoding="utf-8")
    return f
