#!/bin/sh
set -e

echo "Running database migrations..."
npx prisma migrate deploy 2>/dev/null || npx prisma db push

echo "Seeding database (if needed)..."
npx prisma db seed 2>/dev/null || true

echo "Starting backend server..."
exec node dist/server.js
