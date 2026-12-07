plugins {
    alias(libs.plugins.android.application)
}

android {
    namespace = "com.example.harphone"
    compileSdk {
        version = release(37)
    }

    defaultConfig {
        applicationId = "com.example.harphone"   // different from the watch app, so both can exist
        minSdk = 30                              // Android 11 or newer
        targetSdk = 37
        versionCode = 1
        versionName = "1.0"
    }

    buildTypes {
        release {
            optimization {
                enable = false
            }
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_11
        targetCompatibility = JavaVersion.VERSION_11
    }
}

dependencies {
    // MQTT: sends the data to the broker (same library as the watch app)
    implementation("org.eclipse.paho:org.eclipse.paho.client.mqttv3:1.2.5")
}
