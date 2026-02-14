/**
 * prepare-backend-deps.js
 * 
 * Ensures the backend/node_modules directory contains all production
 * dependencies before Electron packaging. In npm workspaces, dependencies
 * are hoisted to the root node_modules/, leaving backend/node_modules empty.
 * This script copies them down so electron-builder can package them.
 */

const path = require('path');
const fs = require('fs');

const rootDir = path.resolve(__dirname, '..', '..');
const backendDir = path.join(rootDir, 'backend');
const rootNodeModules = path.join(rootDir, 'node_modules');
const backendNodeModules = path.join(backendDir, 'node_modules');
const backendPkg = require(path.join(backendDir, 'package.json'));

console.log('\n=== Preparing backend dependencies for Electron packaging ===\n');

// Read production dependencies from backend/package.json
const deps = backendPkg.dependencies || {};
const depNames = Object.keys(deps);

if (depNames.length === 0) {
  console.log('No dependencies found in backend/package.json');
  process.exit(0);
}

console.log(`Found ${depNames.length} production dependencies to resolve.\n`);

// Clean existing backend/node_modules
if (fs.existsSync(backendNodeModules)) {
  console.log('Cleaning existing backend/node_modules...');
  fs.rmSync(backendNodeModules, { recursive: true, force: true });
}
fs.mkdirSync(backendNodeModules, { recursive: true });

// Track all copied packages to avoid duplicates
const copied = new Set();

/**
 * Copy a package from root node_modules to backend/node_modules,
 * then recursively process all its dependencies.
 */
function copyDep(depName) {
  if (copied.has(depName)) return;
  copied.add(depName);

  const srcPath = path.join(rootNodeModules, depName);
  const destPath = path.join(backendNodeModules, depName);

  if (!fs.existsSync(srcPath)) {
    // Some deps are Node.js built-ins (like 'util', 'path', etc) — skip them
    return;
  }

  // For scoped packages, ensure parent directory exists
  if (depName.startsWith('@')) {
    const scopeDir = path.join(backendNodeModules, depName.split('/')[0]);
    if (!fs.existsSync(scopeDir)) {
      fs.mkdirSync(scopeDir, { recursive: true });
    }
  }

  if (!fs.existsSync(destPath)) {
    fs.cpSync(srcPath, destPath, { recursive: true });
  }

  // Read this package's dependencies and copy them recursively
  const depPkgPath = path.join(srcPath, 'package.json');
  if (fs.existsSync(depPkgPath)) {
    try {
      const depPkg = JSON.parse(fs.readFileSync(depPkgPath, 'utf8'));
      const subDeps = Object.keys(depPkg.dependencies || {});
      for (const subDep of subDeps) {
        copyDep(subDep);
      }
    } catch (e) {
      // ignore parse errors
    }
  }

  // ALSO scan nested node_modules inside this package for their deps
  scanNestedNodeModules(srcPath);
}

/**
 * Scan nested node_modules directories within a package for packages
 * that depend on modules at the root level (hoisted deps).
 * e.g. concat-stream/node_modules/readable-stream -> needs process-nextick-args
 */
function scanNestedNodeModules(pkgPath) {
  const nestedNM = path.join(pkgPath, 'node_modules');
  if (!fs.existsSync(nestedNM)) return;

  const entries = fs.readdirSync(nestedNM);
  for (const entry of entries) {
    if (entry.startsWith('.')) continue;
    const entryPath = path.join(nestedNM, entry);

    if (entry.startsWith('@') && fs.statSync(entryPath).isDirectory()) {
      // Scoped package — iterate into it
      const scopedEntries = fs.readdirSync(entryPath);
      for (const scopedEntry of scopedEntries) {
        const scopedPkgPath = path.join(entryPath, scopedEntry, 'package.json');
        if (fs.existsSync(scopedPkgPath)) {
          try {
            const pkg = JSON.parse(fs.readFileSync(scopedPkgPath, 'utf8'));
            const subDeps = Object.keys(pkg.dependencies || {});
            for (const dep of subDeps) { copyDep(dep); }
          } catch (e) {}
        }
        scanNestedNodeModules(path.join(entryPath, scopedEntry));
      }
    } else if (fs.statSync(entryPath).isDirectory()) {
      const nestedPkgPath = path.join(entryPath, 'package.json');
      if (fs.existsSync(nestedPkgPath)) {
        try {
          const pkg = JSON.parse(fs.readFileSync(nestedPkgPath, 'utf8'));
          const subDeps = Object.keys(pkg.dependencies || {});
          for (const dep of subDeps) { copyDep(dep); }
        } catch (e) {}
      }
      // Recurse deeper
      scanNestedNodeModules(entryPath);
    }
  }
}

// Copy all direct dependencies and their transitive deps
for (const depName of depNames) {
  process.stdout.write(`  Copying ${depName}...`);
  copyDep(depName);
  console.log(' ✓');
}

// Also copy .prisma directory (generated Prisma client engine)
const prismaSrc = path.join(rootNodeModules, '.prisma');
const prismaDest = path.join(backendNodeModules, '.prisma');
if (fs.existsSync(prismaSrc) && !fs.existsSync(prismaDest)) {
  console.log('  Copying .prisma (generated client)...');
  fs.cpSync(prismaSrc, prismaDest, { recursive: true });
}

// Copy prisma engine binary directory
const prismaEngineSrc = path.join(rootNodeModules, 'prisma');
const prismaEngineDest = path.join(backendNodeModules, 'prisma');
if (fs.existsSync(prismaEngineSrc) && !fs.existsSync(prismaEngineDest)) {
  console.log('  Copying prisma engine...');
  fs.cpSync(prismaEngineSrc, prismaEngineDest, { recursive: true });
}

// Count what we packaged
const countPackages = (dir) => {
  let count = 0;
  if (!fs.existsSync(dir)) return 0;
  for (const entry of fs.readdirSync(dir)) {
    if (entry.startsWith('.')) continue;
    const full = path.join(dir, entry);
    if (!fs.statSync(full).isDirectory()) continue;
    if (entry.startsWith('@')) {
      count += fs.readdirSync(full).filter(e => {
        const p = path.join(full, e);
        return fs.statSync(p).isDirectory();
      }).length;
    } else {
      count++;
    }
  }
  return count;
};

const totalPackages = countPackages(backendNodeModules);
console.log(`\n✓ ${totalPackages} packages copied to backend/node_modules`);
console.log(`  (${copied.size} unique dependency names resolved)`);

// Verify critical dependencies exist
const critical = ['express', 'cors', 'helmet', 'jsonwebtoken', '@prisma/client', 'ws', 'stripe'];
const missing = critical.filter((dep) => !fs.existsSync(path.join(backendNodeModules, dep)));
if (missing.length > 0) {
  console.error(`\nERROR: Missing critical dependencies: ${missing.join(', ')}`);
  process.exit(1);
}

console.log('✓ All critical dependencies verified\n');
