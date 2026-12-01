# Signlab database recovery

The user explicitly authorized creating a fresh DB to restore the existing website, after the old external MySQL rejected all supplied credentials. Keep the current domain, company introduction, blue branding, responsive browser UI, and company contact address. The reported Activate rejection also requires checking domain/email/account consistency after the website works; approval is not guaranteed and no new application is submitted by this deployment.

Use MySQL 8.4 on the existing EC2 Docker network, a named persistent volume, a dedicated application user, and generated passwords stored in a protected server directory. Do not publish the MySQL port. Preserve other application secrets while backing up and updating DB connection settings. Reuse passwords on redeploy and stop if initialized DB storage exists but its secrets are missing.

Reuse the existing fingerspell, word, and sentence seed implementations. Initialize missing categories after the backend starts, then verify the actual public homepage, lesson APIs, representative videos, and mobile layouts. This is a fresh database; old external user records are not imported. Keep the old external DB untouched.
