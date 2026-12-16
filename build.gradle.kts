// Top-level build file. Versions live in gradle/libs.versions.toml and match
// the antigem base toolchain (AGP 9.5.1 / Kotlin 2.3.20) so the upstream
// import does not need a toolchain change.
plugins {
    alias(libs.plugins.android.application) apply false
    alias(libs.plugins.android.library) apply false
    alias(libs.plugins.compose.compiler) apply false
}
