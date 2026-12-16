plugins {
    alias(libs.plugins.android.library)
}

android {
    namespace = "ai.antigem.jini.ipc"
    compileSdk = 37
    compileSdkMinor = 2

    defaultConfig {
        minSdk = 24
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

dependencies {
    implementation(libs.androidx.core.ktx)
    implementation(project(":core-jini"))
    implementation(project(":jini-tools"))
}
