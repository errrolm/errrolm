import math
import os
import requests
from PIL import Image, ImageDraw, ImageFont

USERNAME = "errrolm"
SCALE = 3
WIDTH, HEIGHT = 640, 250
FRAMES = 120

BG = "#0d1117"
FG = "#b1bac4"
MUTED = "#8b949e"
TEXT = "#c9d1d9"

CHARS = " .:-=+*#%@"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"


def fetch_stats():
    headers = {
        "Authorization": f"Bearer {os.environ['GH_TOKEN']}"
    }

    query = """
    query($login: String!) {
      user(login: $login) {
        repositories(privacy: PUBLIC, ownerAffiliations: OWNER) {
          totalCount
        }
        contributionsCollection {
          contributionCalendar {
            totalContributions
          }
        }
      }
    }
    """

    response = requests.post(
        "https://api.github.com/graphql",
        headers=headers,
        json={
            "query": query,
            "variables": {"login": USERNAME}
        },
        timeout=30
    )

    response.raise_for_status()
    data = response.json()

    if data.get("errors"):
        raise RuntimeError(data["errors"])

    user = data["data"]["user"]

    repos = []
    url = f"https://api.github.com/users/{USERNAME}/repos?per_page=100"

    while url:
        response = requests.get(
            url,
            headers=headers,
            timeout=30
        )

        response.raise_for_status()
        repos.extend(response.json())
        url = response.links.get("next", {}).get("url")

    stars = sum(repo["stargazers_count"] for repo in repos)

    languages = {}

    for repo in repos:
        language = repo["language"]

        if language and not repo["fork"]:
            languages[language] = languages.get(language, 0) + 1

    top_language = max(languages, key=languages.get) if languages else "N/A"

    return [
        ("Repositories", user["repositories"]["totalCount"]),
        ("Contributions", user["contributionsCollection"]
         ["contributionCalendar"]["totalContributions"]),
        ("Stars", stars),
        ("Top language", top_language)
    ]


def render(stats, output="saturn.gif"):
    ascii_font = ImageFont.truetype(FONT, 9 * SCALE)
    text_font = ImageFont.truetype(FONT, 13 * SCALE)
    title_font = ImageFont.truetype(FONT, 19 * SCALE)

    def pos(x, y):
        return round(x * SCALE), round(y * SCALE)

    base = Image.new(
        "RGB",
        (WIDTH * SCALE, HEIGHT * SCALE),
        BG
    )

    draw = ImageDraw.Draw(base)

    draw.text(
        pos(350, 60),
        USERNAME,
        font=title_font,
        fill=TEXT,
        anchor="ls"
    )

    draw.line(
        [pos(350, 76), pos(605, 76)],
        fill="#30363d",
        width=SCALE
    )

    for i, (label, value) in enumerate(stats):
        y = 105 + i * 31

        draw.text(
            pos(350, y),
            label,
            font=text_font,
            fill=MUTED,
            anchor="ls"
        )

        draw.text(
            pos(605, y),
            str(value),
            font=text_font,
            fill=TEXT,
            anchor="rs"
        )

    frames = []
    palette = None

    for frame in range(FRAMES):
        t = 2 * math.pi * frame / FRAMES

        image = base.copy()
        draw = ImageDraw.Draw(image)

        for i in range(40):
            x = 10 + (i * 137.31) % 320
            y = 10 + (i * 73.7) % 230

            alpha = 0.15 + 0.35 * (1 + math.sin(t + i)) / 2

            color = tuple(
                round(b + alpha * (f - b))
                for b, f in zip(
                    (13, 17, 23),
                    (177, 186, 196)
                )
            )

            draw.text(
                pos(x, y),
                ".",
                font=ascii_font,
                fill=color,
                anchor="ms"
            )

        for j in range(-12, 13):
            for i in range(-30, 31):

                x, y = i * 5, j * 9

                u, v = x / 79, y / 79
                r = u * u + v * v

                a = -0.38

                rx = x * math.cos(a) + y * math.sin(a)
                ry = -x * math.sin(a) + y * math.cos(a)

                rr = math.hypot(rx, ry / 0.31)

                ring = 96 < rr < 146 and not 125 < rr < 130
                front = ry > 0

                b = 0

                if ring and (front or r > 1):

                    b = (
                        0.48
                        + 0.2 * math.sin(rr * 1.3)
                        + 0.12 * math.sin(rx * 0.1 + t)
                    )

                elif r <= 1:

                    z = math.sqrt(1 - r)
                    lon = math.atan2(u, z) + t

                    bands = (
                        0.65
                        + 0.18 * math.sin(
                            v * 35 + math.sin(lon * 3) * 0.6
                        )
                        + 0.09 * math.sin(v * 64 + lon * 4)
                    )

                    b = bands * max(
                        0.1,
                        0.28 + 0.75 * (
                            -u * 0.5 - v * 0.25 + z * 0.75
                        )
                    )

                if b > 0:
                    char = CHARS[min(9, max(1, int(b * 10)))]

                    draw.text(
                        pos(170 + x, 129 + y),
                        char,
                        font=ascii_font,
                        fill=FG,
                        anchor="ms"
                    )

        if palette is None:
            palette = image.quantize(
                colors=256,
                dither=Image.Dither.NONE
            )

            frames.append(palette)

        else:
            frames.append(
                image.quantize(
                    palette=palette,
                    dither=Image.Dither.NONE
                )
            )

    frames[0].save(
        output,
        save_all=True,
        append_images=frames[1:],
        duration=40,
        loop=0,
        optimize=True
    )


if __name__ == "__main__":
    render(fetch_stats())
