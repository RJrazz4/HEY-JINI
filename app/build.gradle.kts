import java.util.Properties

plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.compose.compiler)
}

// Versioning: version.json hi sach hai (antigem wali discipline).
// Har release par version_code +1, version_name x.y.z.
val versionText = rootProject.file("version.json").readText()
val versionCodeValue = Regex(""""version_code"\s*:\s*(\d+)""").find(versionText)
    ?.groupValues?.get(1)?.toInt() ?: error("version.json: version_code missing")
val versionNameValue = Regex(""""version_name"\s*:\s*"([^"]+)"""").find(versionText)
    ?.groupValues?.get(1) ?: error("version.json: version_name missing")

// Release signing: keystore kabhi repo me nahi. CI me secret se aata hai
// (RELEASE_KEYSTORE_BASE64 + passwords). Local release ke liye
// keystore.properties (gitignored) — dekho docs/RELEASE.md.
val keystoreProps = Properties().apply {
    val f = rootProject.file("keystore.properties")
    if (f.exists()) f.inputStream().use { load(it) }
}

android {
    // Package naam LOCKED hai: ai.antigem. Termux packages naam ki lambai
    // par byte-for-byte badalte hain — rename = Linux packages tootenge.
    // Branding sirf upar ki parat me hai (naam, icon, rang, bhasha).
    namespace = "ai.antigem"
    compileSdk = 37
    compileSdkMinor = 2

    defaultConfig {
        applicationId = "ai.antigem"
        minSdk = 26
        targetSdk = 36
        versionCode = versionCodeValue
        versionName = versionNameValue
    }

    signingConfigs {
        create("release") {
            val store = keystoreProps.getProperty("storeFile")
            if (store != null) {
                storeFile = file(store)
                storePassword = keystoreProps.getProperty("storePassword")
                keyAlias = keystoreProps.getProperty("keyAlias")
                keyPassword = keystoreProps.getProperty("keyPassword")
            }
        }
    }

    buildTypes {
        // Test APK AntiGem ke SAATH install hota hai: debug variant ka
        // applicationId alag (ai.antigem.jinitest) taaki phone par pehle se
        // chalta AntiGem, uska connect/API setup aur data bilkul na chhuye.
        // Release package ai.antigem hi LOCKED rahega (upar defaultConfig).
        debug {
            applicationIdSuffix = ".jinitest"
            versionNameSuffix = "-test"
        }
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.getByName("release")
                .takeIf { it.storeFile != null }
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    buildFeatures {
        compose = true
    }
}

dependencies {
    implementation(project(":core-jini"))
    implementation(project(":jini-tools"))
    implementation(project(":jini-ipc"))
    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.activity.compose)
    implementation(platform(libs.androidx.compose.bom))
    implementation(libs.androidx.compose.ui)
    implementation(libs.androidx.compose.material3)
}
