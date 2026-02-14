-- CreateTable
CREATE TABLE "ExecutionMetric" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "sessionId" TEXT NOT NULL,
    "data" TEXT NOT NULL,
    "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" DATETIME NOT NULL,
    CONSTRAINT "ExecutionMetric_sessionId_fkey" FOREIGN KEY ("sessionId") REFERENCES "ExecutionSession" ("id") ON DELETE CASCADE ON UPDATE CASCADE
);

-- RedefineTables
PRAGMA defer_foreign_keys=ON;
PRAGMA foreign_keys=OFF;
CREATE TABLE "new_Agent" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "name" TEXT NOT NULL,
    "slug" TEXT NOT NULL,
    "description" TEXT NOT NULL,
    "longDescription" TEXT NOT NULL,
    "version" TEXT NOT NULL DEFAULT '1.0.0',
    "icon" TEXT,
    "category" TEXT NOT NULL,
    "tier" TEXT NOT NULL DEFAULT 'F',
    "domain" TEXT NOT NULL DEFAULT 'general',
    "tags" TEXT NOT NULL,
    "capabilities" TEXT NOT NULL,
    "price" REAL NOT NULL DEFAULT 0,
    "currency" TEXT NOT NULL DEFAULT 'USD',
    "pricingModel" TEXT NOT NULL DEFAULT 'FREE',
    "entryPoint" TEXT NOT NULL,
    "runtime" TEXT NOT NULL DEFAULT 'python',
    "permissions" TEXT NOT NULL,
    "dependencies" TEXT NOT NULL DEFAULT '{}',
    "configSchema" TEXT,
    "inputSchema" TEXT,
    "outputSchema" TEXT,
    "bundlePath" TEXT,
    "status" TEXT NOT NULL DEFAULT 'DRAFT',
    "developerId" TEXT NOT NULL,
    "downloads" INTEGER NOT NULL DEFAULT 0,
    "rating" REAL NOT NULL DEFAULT 0,
    "reviewCount" INTEGER NOT NULL DEFAULT 0,
    "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" DATETIME NOT NULL,
    CONSTRAINT "Agent_developerId_fkey" FOREIGN KEY ("developerId") REFERENCES "User" ("id") ON DELETE RESTRICT ON UPDATE CASCADE
);
INSERT INTO "new_Agent" ("bundlePath", "capabilities", "category", "configSchema", "createdAt", "currency", "dependencies", "description", "developerId", "downloads", "entryPoint", "icon", "id", "inputSchema", "longDescription", "name", "outputSchema", "permissions", "price", "pricingModel", "rating", "reviewCount", "runtime", "slug", "status", "tags", "updatedAt", "version") SELECT "bundlePath", "capabilities", "category", "configSchema", "createdAt", "currency", "dependencies", "description", "developerId", "downloads", "entryPoint", "icon", "id", "inputSchema", "longDescription", "name", "outputSchema", "permissions", "price", "pricingModel", "rating", "reviewCount", "runtime", "slug", "status", "tags", "updatedAt", "version" FROM "Agent";
DROP TABLE "Agent";
ALTER TABLE "new_Agent" RENAME TO "Agent";
CREATE UNIQUE INDEX "Agent_slug_key" ON "Agent"("slug");
PRAGMA foreign_keys=ON;
PRAGMA defer_foreign_keys=OFF;

-- CreateIndex
CREATE UNIQUE INDEX "ExecutionMetric_sessionId_key" ON "ExecutionMetric"("sessionId");
