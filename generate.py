
import os
import math
import requests
from PIL import Image, ImageDraw, ImageFont

USERNAME = "errrolm"
TOKEN = os.environ["GH_TOKEN"]

headers = {"Authorization": f"Bearer {TOKEN}"}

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
    json={"query": query, "variables": {"login": USERNAME}},
    timeout=30
)

response.raise_for_status()
user = response.json()["data"]["user"]

repos = []
page = 1

while True:
    response = requests.get(
        f"https://api.github.com/users/{USERNAME}/repos",
        headers=headers,
        params={"per_page": 100, "page": page},
        timeout=30
    )
    response.raise_for_status()
    batch = response.json()
    repos.extend(batch)

    if len(batch) < 100:
        break

    page += 1

stars = sum(repo["stargazers_count"] for repo in repos)

languages = {}

for repo in repos:
    language = repo["language"]

    if language and not repo["fork"]:
        languages[language] = languages.get(language, 0) + 1

top_language = max(languages, key=languages.get) if languages else "N/A"

stats = [
    ("Repositories", user["repositories"]["totalCount"]),
    ("Contributions", user["contributionsCollection"]
     ["contributionCalendar"]["totalContributions"]),
    ("Stars", stars),
    ("Top language", top_language)
]

BG = "#0d1117"
FG = "#b1bac4"
MUTED = "#8b949e"

font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

ascii_font = ImageFont.truetype(font_path, 9)
text_font = ImageFont.truetype(font_path, 13)
title_font = ImageFont.truetype(font_path, 19)

chars = " .:-=+*#%@"
frames = []

for frame in range(80):
    t = frame * 2 * math.pi / 80

    image = Image.new("RGB", (640, 250), BG)
    draw = ImageDraw.Draw(image)

    for i in range(40):
        x = (i * 137.31) % 320
        y = (i * 73.7) % 230
        shade = int(55 + 35 * (1 + math.sin(t + i)))

        draw.text(
            (x, y), ".",
            font=ascii_font,
            fill=(shade, shade, shade)
        )

    for j in range(-12, 13):
        for i in range(-30, 31):
            x = i * 5
            y = j * 9

            u = x / 79
            v = y / 79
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
                char = chars[min(9, max(1, int(b * 10)))]

                draw.text(
                    (160 + x, 120 + y),
                    char,
                    font=ascii_font,
                    fill=FG
                )

    draw.text(
        (345, 40), USERNAME,
        font=title_font,
        fill="#c9d1d9"
    )

    draw.line((345, 73, 610, 73), fill="#30363d")

    for i, (label, value) in enumerate(stats):
        y = 90 + i * 32

        draw.text(
            (345, y), label,
            font=text_font,
            fill=MUTED
        )

        draw.text(
            (610, y), str(value),
            font=text_font,
            fill="#c9d1d9",
            anchor="ra"
        )

    frames.append(image)

frames[0].save(
    "saturn.gif",
    save_all=True,
    append_images=frames[1:],
    duration=65,
    loop=0,
    optimize=True
)
