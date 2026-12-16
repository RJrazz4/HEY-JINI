pluginManagement {
    repositories {
        google {
            content {
                includeGroupByRegex("androidx.*")
                includeGroupByRegex("com\\.android.*")
                includeGroupByRegex("com\\.google.*")
            }
        }
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google {
            content {
                includeGroupByRegex("androidx.*")
                includeGroupByRegex("com\\.android.*")
                includeGroupByRegex("com\\.google.*")
            }
        }
        mavenCentral()
        maven("https://jitpack.io")
    }
}

plugins {
    id("org.gradle.toolchains.foojay-resolver-convention") version "1.0.0"
}

rootProject.name = "HEY-JINI"

// Core pillars (Phase 1). Antigem upstream modules (:termux-terminal-emulator,
// :termux-am, agy_ide_bridge) join in the base-import step; their projectDirs
// are already reserved in docs/PHASE1-AUDIT-2026-12-16.md.
include(":app")
include(":core-jini")
include(":jini-tools")
include(":jini-ipc")
