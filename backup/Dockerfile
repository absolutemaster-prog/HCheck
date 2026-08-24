FROM postgres:16-alpine

RUN apk upgrade --no-cache \
    && apk add --no-cache restic tzdata \
    && rm -f /usr/local/bin/gosu
COPY run.sh /usr/local/bin/hcheck-backup
RUN chmod 0755 /usr/local/bin/hcheck-backup

ENTRYPOINT ["/usr/local/bin/hcheck-backup"]
