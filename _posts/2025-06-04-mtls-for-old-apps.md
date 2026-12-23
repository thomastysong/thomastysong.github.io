---
title: "mTLS for apps that have never heard of it"
description: "How to give an old app a proper identity without touching the app: put a small proxy next to it. With pictures, one command and four ways it can bite you."
topics: [architecture, secrets]
---

Every company has an app on its laptops that speaks plain HTTP, has never seen a certificate, and can't be retired because something important depends on it.

You could teach it TLS. First you'd have to find the source code, and then the person who understood it. Or you leave it alone and put something small next to it.

{% include fig/mtls-before.html %}

The something small is [Ghostunnel](https://github.com/ghostunnel/ghostunnel). The app talks to it on the same machine. Ghostunnel does the grown-up part.

## What mTLS adds

When you visit a website, the site proves who it is and you prove nothing. The "m" is for mutual: the laptop has to show a certificate too, or the server hangs up.

{% include fig/mtls-ids.html %}

## One command

```bash
ghostunnel client \
  --listen localhost:9999 \
  --target backend.example.com:8443 \
  --keystore device.pem \
  --cacert ca.crt
```

Point the app at `http://localhost:9999` and go home early. Here it is with a test server on port 8443 that says hello to whoever the certificate names:

```
$ curl http://localhost:9999/
hello laptop-42

$ curl --cacert ca.crt https://localhost:8443/
curl: (56) ... tlsv13 alert certificate required
```

The first call goes through the proxy. The second goes straight to the server without a certificate, and gets nowhere.

## On more than one laptop

With a few thousand laptops, the hard part is the certificates.

{% include fig/mtls-cert.html %}

On a Mac or a Windows machine, `--keychain-identity` reads the certificate from the system's own store, so the private key isn't sitting in a file. Try it on one laptop before you try it on all of them.

## Four ways it can bite you

**1. Localhost isn't a lock.** Any program on the laptop can use that port, and the server will greet it as laptop-42. If the app can talk to a Unix socket, use one and set its permissions. That keeps other users out, though not other programs running as you.

{% include fig/mtls-door.html %}

**2. The server sees the wrong name.** The app thinks it's talking to `localhost:9999`, so that's the host name it sends. A server that sorts traffic by name will be confused.

**3. Redirects walk out the door.** If the server answers "go to `https://backend...`", the app tries to go there directly, without the proxy and without a certificate. That fails, and you get a ticket.

**4. Renewal day.** When the certificate is renewed, Ghostunnel keeps using the old one until you tell it. Everything's fine until the old one expires, and then everything isn't, all at once. Send it a `SIGHUP`, or set `--timed-reload`. Windows doesn't have that signal, so use the timer there.

One thing it gets right: run like this, Ghostunnel won't listen on anything but the local machine unless you add a flag called `--unsafe-listen`. That's a well-named flag.

## Should you?

| If... | Then... |
|---|---|
| The app can't change, and you need to know which machine is calling | Yes, use it |
| It's your app and it already has a decent TLS library | Do it in the app |
| You need to know which *person* is calling | It's not enough. This proves the laptop, not who's typing |

A proxy like this is a patch, and I mean that kindly. It buys you a proper identity on every call today, and time to deal with the app later. Later is allowed to be a long time.
