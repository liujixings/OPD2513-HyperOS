#!/usr/bin/env python3
"""Validate an OTA Release's signed catalog against GitHub-computed asset digests."""

import argparse
import base64
import json
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.parse import unquote, urlparse


def resources(feed):
    for item in feed["environment_probes"].values():
        yield item
    for item in feed["root_probes"].values():
        yield item
    for item in feed["updates"]:
        yield item["payload"]
        yield item["metadata"]


def asset_location(resource, repository):
    url = urlparse(resource["url"])
    prefix = "/" + repository + "/releases/download/"
    if url.scheme != "https" or url.netloc != "github.com" or not url.path.startswith(prefix):
        raise ValueError("Asset URL is outside the configured release repository")
    suffix = url.path[len(prefix):].split("/")
    if len(suffix) != 2 or not all(suffix):
        raise ValueError("Expected a version-pinned release asset URL")
    return unquote(suffix[0]), unquote(suffix[1])


def verify_assets(document, repository, lookup):
    if document.get("schema") != 1 or document.get("device") != "ossi" or document.get("project") != "25927":
        raise ValueError("Catalog schema or device mismatch")
    releases = document.get("releases", [document])
    count = 0
    for release in releases:
        for resource in resources(release):
            parts = resource.get("parts", [resource])
            if sum(part["bytes"] for part in parts) != resource["bytes"]:
                raise ValueError("Multipart asset size mismatch")
            for part in parts:
                if not re.fullmatch(r"[0-9a-f]{64}", part["sha256"]) or not 0 < part["bytes"] < 2 * 1024**3:
                    raise ValueError("Invalid release asset size or digest")
                tag, name = asset_location(part, repository)
                actual = lookup(tag, name)
                if actual["size"] != part["bytes"] or actual.get("digest") != "sha256:" + part["sha256"]:
                    raise ValueError("GitHub asset does not match signed catalog: " + name)
                count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--certificate", type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temporary:
        directory = Path(temporary)
        subprocess.run(["gh", "release", "download", args.tag, "--repo", args.repository,
                        "--pattern", "feed.json", "--dir", str(directory)], check=True)
        envelope = json.loads((directory / "feed.json").read_text())
        content = base64.b64decode(envelope["signed"], validate=True)
        signature = base64.b64decode(envelope["signature"], validate=True)
        (directory / "signature").write_bytes(signature)
        (directory / "public.pem").write_bytes(subprocess.check_output(
            ["openssl", "x509", "-in", str(args.certificate), "-pubkey", "-noout"]))
        subprocess.run(["openssl", "dgst", "-sha256", "-verify", str(directory / "public.pem"),
                        "-signature", str(directory / "signature")], input=content, check=True)
        cache = {}

        def lookup(tag, name):
            if tag not in cache:
                data = subprocess.check_output(["gh", "api", "repos/" + args.repository + "/releases/tags/" + tag])
                cache[tag] = {item["name"]: item for item in json.loads(data)["assets"]}
            return cache[tag][name]

        count = verify_assets(json.loads(content), args.repository, lookup)
        print("PASS signed OTA catalog and", count, "asset references")


if __name__ == "__main__":
    main()
