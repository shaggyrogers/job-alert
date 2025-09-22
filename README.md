# README

Toy project which scrapes seek.com.au and sends push notifications for new software dev job listings in Melbourne.

* **NOTE:** There's no need to actually use this, as SEEK provides the same functionality via their Job Alerts feature.

## Requirements

* Python 3.8+
* uv

## Installation

1. Install dependencies via uv:

    > uv sync

2. Retrieve browser binaries for playwright:

    > uv run playwright install

3. Add your Pushbullet token to .pushbullet-token:

    > echo "YOUR_PUSHBULLET_TOKEN" > .pushbullet-token

## Usage

    > uv run python main.py
