# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

import logging
import os
import shutil
import subprocess
import sys
from pathlib import Path

logger = logging.getLogger(__name__)


def run_sas_batch_job(
    sas_file,
    user,
    password,
    cli_path="/root/sas-viya",
    cert_file="/home/locust/trustedcerts.pem",
    profile="Default",
    context_name="default",
    job_name=None,
    setup_files=True,
    config_src="/lotest/src/config.json",
    config_dest_dir="/root/.sas",
    cert_src="/lotest/src/trustedcerts.pem",
):
    """Log in to the SAS Viya CLI and submit a .sas program as a batch job.

    Args:
        sas_file:     Path to the .sas program to submit (e.g. hello_viya.sas).
        user:         Viya username.
        password:     Viya password.
        cli_path:     Path to the sas-viya CLI executable.
        cert_file:    Trusted CA bundle used for SSL (exported as SSL_CERT_FILE).
        profile:      CLI profile to use.
        context_name: Compute context the job runs in.
        job_name:     Job name; defaults to the .sas file name without extension.
        setup_files:  If True, copy config.json and the trusted cert into place
                      before logging in (set False if already done).
        config_src:   Source config.json to copy.
        config_dest_dir: Directory the CLI reads config.json from.
        cert_src:     Source trusted certs file; copied to cert_file.

    Returns:
        subprocess.CompletedProcess for the job submission.

    Raises:
        FileNotFoundError: if sas_file does not exist.
        RuntimeError: if login fails.
    """
    sas_path = Path(sas_file).resolve()
    if not sas_path.is_file():
        raise FileNotFoundError(f"SAS file not found: {sas_path}")

    job_name = job_name or sas_path.stem
    env = {**os.environ, "SSL_CERT_FILE": cert_file}

    # Put config.json and the trusted certs where the CLI expects them
    if setup_files:
        os.makedirs(config_dest_dir, exist_ok=True)
        config_dest = Path(config_dest_dir) / Path(config_src).name
        shutil.copy(config_src, config_dest)
        os.chmod(config_dest, 0o777)
        logger.info("config.json contents:\n%s", config_dest.read_text())

        shutil.copy(cert_src, cert_file)
        logger.info("SSL_CERT_FILE set to %s", cert_file)

    # Authenticate
    logger.info("User %s is authenticating to the SAS Viya CLI", user)
    login = subprocess.run(
        [cli_path, "--profile", profile, "authenticate", "login",
         "-u", user, "-p", password],
        env=env, capture_output=True, text=True,
    )
    if login.returncode != 0:
        raise RuntimeError(
            f"Login failed for {user} (exit {login.returncode}): {login.stderr.strip()}"
        )
    logger.info("User %s authenticated successfully", user)

    # Submit the batch job and wait for results
    logger.info("User %s is submitting %s", user, sas_path.name)
    result = subprocess.run(
        [cli_path, "batch", "jobs", "submit-pgm",
         "-c", context_name,
         "--job-name", job_name,
         "--wait-results",
         "--rem-pgm-path", sas_path.name,
         "--job-file", str(sas_path),
         "--sas-option", f"-sysparm {user}"],
        env=env, capture_output=True, text=True,
    )

    logger.info("Command output: %s", result.stdout)
    if result.returncode != 0:
        logger.error("Job exited with code %s: %s", result.returncode, result.stderr.strip())
    logger.info("User %s finished running %s", user, sas_path.name)
    return result


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    if len(sys.argv) != 4:
        sys.exit("Usage: python sasviya_batch.py <file.sas> <user> <password>")
    proc = run_sas_batch_job(sys.argv[1], sys.argv[2], sys.argv[3])
    sys.exit(proc.returncode)