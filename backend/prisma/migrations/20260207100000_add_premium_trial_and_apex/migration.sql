-- CreateTable
CREATE TABLE "PremiumTrial" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "userId" TEXT NOT NULL,
    "tier" TEXT NOT NULL DEFAULT 'APEX',
    "status" TEXT NOT NULL DEFAULT 'ACTIVE',
    "startedAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "expiresAt" DATETIME NOT NULL,
    "notifiedAt" DATETIME,
    "convertedAt" DATETIME,
    "executionsUsed" INTEGER NOT NULL DEFAULT 0,
    "agentsUsed" TEXT NOT NULL DEFAULT '[]',
    "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" DATETIME NOT NULL,
    CONSTRAINT "PremiumTrial_userId_fkey" FOREIGN KEY ("userId") REFERENCES "User" ("id") ON DELETE CASCADE ON UPDATE CASCADE
);

-- CreateIndex
CREATE UNIQUE INDEX "PremiumTrial_userId_key" ON "PremiumTrial"("userId");

-- Migrate existing ENTERPRISE subscriptions to APEX
UPDATE "Subscription" SET "tier" = 'APEX' WHERE "tier" = 'ENTERPRISE';
