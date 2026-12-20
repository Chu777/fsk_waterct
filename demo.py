import os

ROOT = "fsk_waterctl"

FILES = {
    ".github/workflows/build.yml": """name: Build APK

on:
  push:
    branches: [ main ]
  workflow_dispatch:

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up JDK 17
        uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: 17

      - name: Setup Gradle
        uses: gradle/actions/setup-gradle@v4

      - name: Generate wrapper
        run: gradle wrapper --gradle-version 8.7

      - name: Build debug APK
        run: chmod +x gradlew && ./gradlew assembleDebug

      - name: Upload APK
        uses: actions/upload-artifact@v4
        with:
          name: waterctl68-debug
          path: app/build/outputs/apk/debug/*.apk
""",

    "settings.gradle.kts": """pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}
rootProject.name = "waterctl68"
include(":app")
""",

    "build.gradle.kts": """plugins {
    id("com.android.application") version "8.5.2" apply false
    id("org.jetbrains.kotlin.android") version "1.9.24" apply false
}
""",

    "gradle.properties": """org.gradle.jvmargs=-Xmx2048m -Dfile.encoding=UTF-8
android.useAndroidX=true
kotlin.code.style=official
android.nonTransitiveRClass=true
""",

    "app/build.gradle.kts": """plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.example.waterctl68"
    compileSdk = 34

    defaultConfig {
        applicationId = "com.example.waterctl68"
        minSdk = 24
        targetSdk = 34
        versionCode = 1
        versionName = "1.0"
    }

    buildTypes {
        release {
            isMinifyEnabled = false
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = "17"
    }
}

dependencies {
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.appcompat:appcompat:1.7.0")
    implementation("com.google.android.material:material:1.12.0")
    implementation("androidx.constraintlayout:constraintlayout:2.1.4")
}
""",

    "app/src/main/AndroidManifest.xml": """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <uses-permission android:name="android.permission.BLUETOOTH"
        android:maxSdkVersion="30" />
    <uses-permission android:name="android.permission.BLUETOOTH_ADMIN"
        android:maxSdkVersion="30" />
    <uses-permission android:name="android.permission.ACCESS_FINE_LOCATION"
        android:maxSdkVersion="30" />
    <uses-permission android:name="android.permission.BLUETOOTH_SCAN"
        android:usesPermissionFlags="neverForLocation" />
    <uses-permission android:name="android.permission.BLUETOOTH_CONNECT" />

    <application
        android:allowBackup="true"
        android:label="水控器"
        android:supportsRtl="true"
        android:theme="@style/Theme.AppCompat.Light.DarkActionBar">
        <activity android:name=".MainActivity"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
""",

    "app/src/main/res/layout/activity_main.xml": """<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:layout_width="match_parent"
    android:layout_height="match_parent"
    android:orientation="vertical"
    android:padding="24dp"
    android:gravity="center">

    <Button android:id="@+id/btnConnect" android:layout_width="match_parent"
        android:layout_height="wrap_content" android:text="连接水控器" />
    <Button android:id="@+id/btnOpen" android:layout_width="match_parent"
        android:layout_height="wrap_content" android:text="开启热水" />
    <Button android:id="@+id/btnClose" android:layout_width="match_parent"
        android:layout_height="wrap_content" android:text="结束热水" />

    <TextView android:id="@+id/status" android:layout_width="match_parent"
        android:layout_height="wrap_content" android:layout_marginTop="24dp"
        android:textSize="14sp" android:text="就绪" />
</LinearLayout>
""",

    "app/src/main/java/com/example/waterctl68/WaterProtocol.kt": """package com.example.waterctl68

object WaterProtocol {

    const val SERVICE_UUID = "0000ffe0-0000-1000-8000-00805f9b34fb"
    const val CHAR_UUID    = "0000ffe1-0000-1000-8000-00805f9b34fb"
    const val CLOSE_FRAME  = "6810AAAAAAAAAAAAAA153316"

    fun reverseDeviceName(name: String): String {
        var n = "0$name"
        if (n.length % 2 != 0) n = "0$n"
        val sb = StringBuilder()
        var i = n.length
        while (i > 0) {
            if (i % 2 == 1) sb.append(n.substring(i - 1, i + 1))
            i--
        }
        return sb.toString().uppercase()
    }

    fun checksum(hexBody: String): String {
        var sum = 0
        var i = 0
        while (i < hexBody.length) {
            sum += hexBody.substring(i, i + 2).toInt(16)
            i += 2
        }
        return String.format("%02X", sum and 0xFF)
    }

    fun buildFrame(bodyHex: String): String {
        val b = bodyHex.uppercase()
        return b + checksum(b) + "16"
    }

    fun buildQueryFrame(reversedName: String): String {
        return buildFrame("6810${reversedName}00000013")
    }

    fun calcEncrypt(deviceStr: String): String {
        val byte9 = deviceStr.substring(16, 18).toInt(16)
        return String.format("%02X", byte9 xor 0xAA)
    }

    fun buildOpenFrame(reversedName: String, encrypt: String): String {
        return buildFrame("6810${reversedName}000000${encrypt}14c800")
    }

    fun hexToBytes(hex: String): ByteArray {
        return hex.chunked(2).map { it.toInt(16).toByte() }.toByteArray()
    }

    fun bytesToHex(bytes: ByteArray): String {
        return bytes.joinToString("") { String.format("%02X", it) }
    }
}
""",

    "app/src/main/java/com/example/waterctl68/WaterBleManager.kt": """package com.example.waterctl68

import android.annotation.SuppressLint
import android.bluetooth.*
import android.bluetooth.le.ScanCallback
import android.bluetooth.le.ScanResult
import android.content.Context
import android.os.Handler
import android.os.Looper
import java.util.UUID

class WaterBleManager(
    private val context: Context,
    private val onState: (String) -> Unit
) {
    private val handler = Handler(Looper.getMainLooper())
    private var gatt: BluetoothGatt? = null
    private var writeChar: BluetoothGattCharacteristic? = null
    private var reversedName = ""
    private var pendingOpen = false
    private var gotDeviceStr = false

    private val serviceUuid: UUID = UUID.fromString(WaterProtocol.SERVICE_UUID)
    private val charUuid: UUID = UUID.fromString(WaterProtocol.CHAR_UUID)

    private val scanCallback = object : ScanCallback() {
        @SuppressLint("MissingPermission")
        override fun onScanResult(callbackType: Int, result: ScanResult) {
            val name = result.device.name ?: return
            if (name.startsWith("0032464")) {
                stopScan()
                onState("发现设备：$name，正在连接…")
                gatt = result.device.connectGatt(context, false, gattCallback, BluetoothDevice.TRANSPORT_LE)
            }
        }
    }

    @SuppressLint("MissingPermission")
    fun startScan() {
        val adapter = (context.getSystemService(Context.BLUETOOTH_SERVICE) as BluetoothManager).adapter
        if (adapter == null || !adapter.isEnabled) {
            onState("蓝牙未开启")
            return
        }
        onState("正在扫描…")
        adapter.bluetoothLeScanner?.startScan(scanCallback)
        handler.postDelayed({ stopScan() }, 10_000)
    }

    @SuppressLint("MissingPermission")
    fun stopScan() {
        val adapter = (context.getSystemService(Context.BLUETOOTH_SERVICE) as BluetoothManager).adapter
        adapter?.bluetoothLeScanner?.stopScan(scanCallback)
    }

    private val gattCallback = object : BluetoothGattCallback() {
        @SuppressLint("MissingPermission")
        override fun onConnectionStateChange(g: BluetoothGatt, status: Int, newState: Int) {
            if (newState == BluetoothProfile.STATE_CONNECTED) {
                onState("已连接，发现服务…")
                g.discoverServices()
            } else if (newState == BluetoothProfile.STATE_DISCONNECTED) {
                onState("连接断开")
                g.close()
                gatt = null
            }
        }

        @SuppressLint("MissingPermission")
        override fun onServicesDiscovered(g: BluetoothGatt, status: Int) {
            val service = g.getService(serviceUuid) ?: run {
                onState("找不到 FFE0 服务")
                return
            }
            val char = service.getCharacteristic(charUuid) ?: run {
                onState("找不到 FFE1 特征")
                return
            }
            writeChar = char
            g.setCharacteristicNotification(char, true)

            val desc = char.getDescriptor(UUID.fromString("00002902-0000-1000-8000-00805f9b34fb"))
            desc?.value = BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE
            g.writeDescriptor(desc)
            onState("通知已开启")
        }

        override fun onDescriptorWrite(g: BluetoothGatt, d: BluetoothGattDescriptor, status: Int) {
            val name = g.device.name ?: ""
            reversedName = WaterProtocol.reverseDeviceName(name)
            onState("连接就绪，发送查询帧…")
            sendQuery()
        }

        @Suppress("DEPRECATION")
        override fun onCharacteristicChanged(g: BluetoothGatt, characteristic: BluetoothGattCharacteristic) {
            val value = characteristic.value ?: return
            val hex = WaterProtocol.bytesToHex(value)
            onState("收到：$hex")

            if (!gotDeviceStr && hex.length >= 32 && hex.startsWith("6810")) {
                gotDeviceStr = true
                val encrypt = WaterProtocol.calcEncrypt(hex)
                onState("encrypt = $encrypt")

                if (pendingOpen) {
                    pendingOpen = false
                    val openFrame = WaterProtocol.buildOpenFrame(reversedName, encrypt)
                    onState("发送开阀帧：$openFrame")
                    writeHex(g, openFrame)
                }
            }
        }
    }

    @SuppressLint("MissingPermission")
    private fun sendQuery() {
        gotDeviceStr = false
        val frame = WaterProtocol.buildQueryFrame(reversedName)
        onState("查询帧：$frame")
        writeHex(gatt, frame)
    }

    @Suppress("DEPRECATION")
    @SuppressLint("MissingPermission")
    private fun writeHex(g: BluetoothGatt?, hex: String) {
        val char = writeChar ?: return
        val bytes = WaterProtocol.hexToBytes(hex)

        if (bytes.size > 20) {
            char.writeType = BluetoothGattCharacteristic.WRITE_TYPE_DEFAULT
            char.value = bytes.copyOfRange(0, 20)
            g?.writeCharacteristic(char)
            handler.postDelayed({
                char.writeType = BluetoothGattCharacteristic.WRITE_TYPE_DEFAULT
                char.value = bytes.copyOfRange(20, bytes.size)
                g?.writeCharacteristic(char)
            }, 150)
        } else {
            char.writeType = BluetoothGattCharacteristic.WRITE_TYPE_DEFAULT
            char.value = bytes
            g?.writeCharacteristic(char)
        }
    }

    fun open() {
        val g = gatt ?: run { onState("未连接"); return }
        pendingOpen = true
        gotDeviceStr = false
        sendQuery()
    }

    fun close() {
        val g = gatt ?: run { onState("未连接"); return }
        onState("发送关阀帧")
        writeHex(g, WaterProtocol.CLOSE_FRAME)
        handler.postDelayed({
            g.disconnect()
            onState("已断开")
        }, 500)
    }
}
""",

    "app/src/main/java/com/example/waterctl68/MainActivity.kt": """package com.example.waterctl68

import android.Manifest
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.widget.Button
import android.widget.TextView
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat

class MainActivity : AppCompatActivity() {

    private lateinit var ble: WaterBleManager
    private lateinit var status: TextView

    private val permLauncher = registerForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) { _ -> }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)

        status = findViewById(R.id.status)
        val btnConnect = findViewById<Button>(R.id.btnConnect)
        val btnOpen = findViewById<Button>(R.id.btnOpen)
        val btnClose = findViewById<Button>(R.id.btnClose)

        ble = WaterBleManager(this) { msg ->
            runOnUiThread { status.text = msg }
        }

        btnConnect.setOnClickListener {
            if (needPermissions()) {
                permLauncher.launch(arrayOf(
                    Manifest.permission.BLUETOOTH_SCAN,
                    Manifest.permission.BLUETOOTH_CONNECT
                ))
            } else {
                ble.startScan()
            }
        }
        btnOpen.setOnClickListener { ble.open() }
        btnClose.setOnClickListener { ble.close() }
    }

    private fun needPermissions(): Boolean {
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            ContextCompat.checkSelfPermission(this, Manifest.permission.BLUETOOTH_SCAN) != PackageManager.PERMISSION_GRANTED ||
            ContextCompat.checkSelfPermission(this, Manifest.permission.BLUETOOTH_CONNECT) != PackageManager.PERMISSION_GRANTED
        } else {
            ContextCompat.checkSelfPermission(this, Manifest.permission.ACCESS_FINE_LOCATION) != PackageManager.PERMISSION_GRANTED
        }
    }
}
""",
}


def main():
    for rel_path, content in FILES.items():
        full_path = os.path.join(ROOT, rel_path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"已生成: {full_path}")
    print(f"\n全部完成，根目录: {ROOT}")


if __name__ == "__main__":
    main()