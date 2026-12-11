FROM php:8.4-apache-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl git libfreetype6-dev libicu-dev libjpeg62-turbo-dev libpng-dev \
    libpq-dev libxml2-dev libzip-dev && \
    docker-php-ext-configure gd --with-freetype --with-jpeg && \
    docker-php-ext-install -j"$(nproc)" gd intl opcache pgsql soap zip && \
    rm -rf /var/lib/apt/lists/*

# Moodle 5.0.12 from the tested stable branch.
ARG MOODLE_COMMIT=2d62d8b15891ee5c491e89713e079d96e47c918f
RUN git init /opt/moodle && \
    git -C /opt/moodle fetch --depth=1 https://github.com/moodle/moodle.git "$MOODLE_COMMIT" && \
    git -C /opt/moodle checkout --detach FETCH_HEAD && \
    rm -rf /opt/moodle/.git && \
    sed -i 's|/var/www/html|/opt/moodle|g' /etc/apache2/sites-available/000-default.conf && \
    printf '<Directory /opt/moodle>\nRequire all granted\n</Directory>\n' > /etc/apache2/conf-enabled/moodle.conf && \
    printf 'max_input_vars=5000\n' > /usr/local/etc/php/conf.d/moodle.ini
COPY tools/provision.php /opt/moodle/local/eduqa_provision.php
COPY docker/start.sh /usr/local/bin/eduqa-start
RUN sed -i 's/\r$//' /usr/local/bin/eduqa-start && chmod +x /usr/local/bin/eduqa-start
ENTRYPOINT ["/usr/local/bin/eduqa-start"]
