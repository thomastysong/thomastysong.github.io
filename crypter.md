---
title: Crypter
description: "A 2022 project: rotate local admin passwords and send them somewhere safe."
permalink: /crypter/
---

Crypter is a small Go service and a set of Go clients that handle secrets on endpoints. It sits in front of [Crypt-Server](https://github.com/grahamgilbert/Crypt-Server), Graham Gilbert's Django app for storing recovery keys, and controls what gets sent to it.

I wrote it in 2022 and ran the server side on AWS: Docker on EC2 behind an HTTPS Nginx proxy, with Postgres on RDS. The code is at [ten16thomasg/crypter](https://github.com/ten16thomasg/crypter).

**Status:** the password part works. The locker is only a placeholder in the public code. The API isn't stable, and I haven't touched it since 2023.

## What it does

**Crypter-API** is the part in the middle. It keeps the list of events that clients are meant to check.

**Crypter-Client** was meant to have two jobs:

- **LAPS to Crypt.** Creates a local admin account, rotates its password and sends the new one to the Crypt server. You pick the strength in a config file.
- **Locker.** The plan: subscribe to the API and lock or unlock the machine depending on the answer. Locking would mean changing who's in the local groups, rotating the admin password, clearing cached logins and restarting.

## The API

| Method | Path | What you get |
|---|---|---|
| `GET` | `/api/v1/events` | All events. `?limit=40` returns at most 40. |
| `GET` | `/api/v1/event?id=…` | One event |
| `POST` | `/api/v1/event` | Creates an event |
| `DELETE` | `/api/v1/event?id=…` | Deletes one event |

An event looks like this:

```json
{
  "name": "Desktop-12345",
  "Platform": "Windows",
  "state": "Lock",
  "serial_number": "698HG356I",
  "slot": {
    "start_time": "2020-12-11T09:00:00+05:30",
    "end_time": "2020-12-11T15:00:00+05:30"
  }
}
```

## Run it

```bash
git clone https://github.com/ten16thomasg/crypter
cd crypter/api
docker-compose up
```

That's the API. The client is in `crypter/client`. It only runs on Windows, but you can build it from anywhere:

```bash
cd crypter/client
go mod tidy
GOOS=windows GOARCH=amd64 go build -o build/crypter-windows.exe
```
