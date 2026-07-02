"""
Unsplash Source Alternative
----------------------------
A tiny self-hosted image API you can drop into any app as an <img src="">.

Endpoints:
  /random                          -> random photo, any size
  /random/800x600                  -> random photo, sized 800x600
  /photo?query=cat                 -> random photo matching a keyword
  /photo?query=cat&w=800&h=600     -> keyword photo, sized
  /featured?query=dog              -> alias of /photo (matches old API naming)

All endpoints respond with a 302 redirect straight to the real image file,
so you can use the URL directly as an <img src>, CSS background-image, etc.

Setup:
  1. Get a free Access Key: https://unsplash.com/developers -> "New Application"
  2. pip install flask requests
  3. set UNSPLASH_ACCESS_KEY (see below)
  4. python app.py
  5. Try: http://localhost:5000/photo?query=cat
"""

import os
import requests
from flask import Flask, redirect, request, abort

app = Flask(__name__)

# Put your key here, or better: set it as an environment variable
# export UNSPLASH_ACCESS_KEY=your_key_here   (Linux/Mac/WSL)
# set UNSPLASH_ACCESS_KEY=your_key_here      (Windows cmd)
ACCESS_KEY = os.environ.get("UNSPLASH_ACCESS_KEY", "")

UNSPLASH_RANDOM_URL = "https://api.unsplash.com/photos/random"


def get_random_photo_url(query=None, width=None, height=None):
    if not ACCESS_KEY:
        abort(500, description="Missing UNSPLASH_ACCESS_KEY. Set it as an env var.")

    params = {"client_id": ACCESS_KEY}
    if query:
        params["query"] = query

    resp = requests.get(UNSPLASH_RANDOM_URL, params=params, timeout=10)

    if resp.status_code == 404:
        abort(404, description=f"No photos found for query '{query}'")
    if resp.status_code == 403:
        abort(403, description="Unsplash rate limit hit (demo apps: 50 requests/hour)")
    resp.raise_for_status()

    data = resp.json()
    image_url = data["urls"]["regular"]  # base image url, supports imgix params

    # Unsplash image URLs are imgix-powered, so we can request an exact size
    # by appending width/height params instead of downloading + resizing.
    if width or height:
        sep = "&" if "?" in image_url else "?"
        image_url += f"{sep}fit=crop"
        if width:
            image_url += f"&w={width}"
        if height:
            image_url += f"&h={height}"

    return image_url


@app.route("/random")
@app.route("/random/<size>")
def random_photo(size=None):
    width = height = None
    if size and "x" in size:
        w, h = size.lower().split("x", 1)
        width, height = int(w), int(h)
    url = get_random_photo_url(width=width, height=height)
    return redirect(url, code=302)


@app.route("/photo")
@app.route("/featured")
def photo_by_query():
    query = request.args.get("query") or request.args.get("keyword")
    width = request.args.get("w", type=int)
    height = request.args.get("h", type=int)
    if not query:
        abort(400, description="Missing ?query= (or ?keyword=) parameter")
    url = get_random_photo_url(query=query, width=width, height=height)
    return redirect(url, code=302)


@app.route("/")
def index():
    return """
    <h2>Unsplash Source Alternative</h2>
    <p>Try these:</p>
    <ul>
      <li><a href="/random">/random</a></li>
      <li><a href="/random/800x600">/random/800x600</a></li>
      <li><a href="/photo?query=cat">/photo?query=cat</a></li>
      <li><a href="/photo?query=cat&w=800&h=600">/photo?query=cat&w=800&h=600</a></li>
    </ul>
    """


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
