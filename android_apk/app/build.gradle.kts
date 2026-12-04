plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "id.alarmadzan.app"
    compileSdk = 35

    defaultConfig {
        applicationId = "id.alarmadzan.app"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "1.0.0"
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            // Menandatangani APK release dengan debug key agar langsung bisa di-install dari GitHub Actions
            signingConfig = signingConfigs.getByName("debug")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    // Penting: jangan kompres file MP3/WAV di dalam assets agar MediaPlayer bisa langsung memutar via AssetFileDescriptor
    androidResources {
        noCompress += listOf("mp3", "wav")
    }
}

dependencies {
    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.appcompat:appcompat:1.7.0")
    implementation("androidx.webkit:webkit:1.12.1")
}
