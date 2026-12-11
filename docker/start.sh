#!/bin/sh
set -eu

case "$MOODLE_URL" in
    http://localhost:8080|http://127.0.0.1:8080) ;;
    *) echo 'Set MOODLE_URL=http://localhost:8080 for this local stack.' >&2; exit 1 ;;
esac
chown www-data:www-data /var/moodledata
if [ ! -f /var/moodleconfig/config.php ]; then
    chown www-data:www-data /opt/moodle
    if ! su -p -s /bin/sh www-data -c '
        php /opt/moodle/admin/cli/install.php --non-interactive --agree-license \
          --wwwroot="$MOODLE_URL" --dataroot=/var/moodledata \
          --dbtype=pgsql --dbhost=db --dbname=moodle --dbuser=moodle \
          --dbpass="$MOODLE_DB_PASSWORD" --fullname="EduBridge QA Moodle" \
          --shortname=EduQA --adminuser="$MOODLE_ADMIN_USERNAME" \
          --adminpass="$MOODLE_ADMIN_PASSWORD" --adminemail=admin@example.invalid
    '; then
        rm -f /opt/moodle/config.php
        exit 1
    fi
    # Use PostgreSQL session locking for independent browser workers.
    sed -i '/^require_once/i $CFG->session_handler_class = \"\\\\core\\\\session\\\\database\";' /opt/moodle/config.php
    install -m 0640 -g www-data /opt/moodle/config.php /var/moodleconfig/config.php
fi
# Keep config.php in Moodle's root so its __DIR__ always resolves correctly.
install -m 0640 -g www-data /var/moodleconfig/config.php /opt/moodle/config.php
chown root:root /opt/moodle
EDU_LOCAL_BOOTSTRAP=1 su -p -s /bin/sh www-data -c 'php /opt/moodle/local/eduqa_provision.php'
# Clean Moodle 5 installs queue the question-bank migration before quiz editing.
su -p -s /bin/sh www-data -c 'php /opt/moodle/admin/cli/adhoc_task.php --execute'
exec apache2-foreground
