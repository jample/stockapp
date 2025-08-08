#!/bin/bash

# MongoDB management script for the stock analytics app

MONGODB_PATH="/usr/local/mongodb/bin"
MONGODB_DATA="/usr/local/var/mongodb"
MONGODB_LOG="/usr/local/var/log/mongodb/mongo.log"

case "$1" in
    start)
        echo "Starting MongoDB..."
        if pgrep -f mongod > /dev/null; then
            echo "MongoDB is already running"
        else
            $MONGODB_PATH/mongod --dbpath $MONGODB_DATA --logpath $MONGODB_LOG --fork
            echo "MongoDB started successfully"
        fi
        ;;
    stop)
        echo "Stopping MongoDB..."
        if pgrep -f mongod > /dev/null; then
            pkill -f mongod
            echo "MongoDB stopped"
        else
            echo "MongoDB is not running"
        fi
        ;;
    status)
        if pgrep -f mongod > /dev/null; then
            echo "MongoDB is running"
            echo "Process: $(pgrep -f mongod)"
            echo "Port: $(lsof -i :27017 | grep LISTEN || echo 'Not listening on 27017')"
        else
            echo "MongoDB is not running"
        fi
        ;;
    restart)
        $0 stop
        sleep 2
        $0 start
        ;;
    *)
        echo "Usage: $0 {start|stop|status|restart}"
        exit 1
        ;;
esac