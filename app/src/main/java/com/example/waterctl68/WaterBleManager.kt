package com.example.waterctl68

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
    private val onState: (String) -> Unit,
    private val onDeviceFound: (name: String, address: String) -> Unit,
    private val onConnected: (name: String) -> Unit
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
            val device = result.device
            val name = device.name ?: result.scanRecord?.deviceName ?: return
            if (name.isNotBlank()) {
                onDeviceFound(name, device.address)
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
        handler.postDelayed({ stopScan() }, 12_000)
    }

    @SuppressLint("MissingPermission")
    fun stopScan() {
        val adapter = (context.getSystemService(Context.BLUETOOTH_SERVICE) as BluetoothManager).adapter
        adapter?.bluetoothLeScanner?.stopScan(scanCallback)
    }

    @SuppressLint("MissingPermission")
    fun connectTo(address: String) {
        stopScan()
        val adapter = (context.getSystemService(Context.BLUETOOTH_SERVICE) as BluetoothManager).adapter
        val device = adapter?.getRemoteDevice(address) ?: run {
            onState("无效设备地址")
            return
        }
        onState("正在连接 $address…")
        gatt = device.connectGatt(context, false, gattCallback, BluetoothDevice.TRANSPORT_LE)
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
            val name = g.device.name ?: "未知设备"
            reversedName = WaterProtocol.reverseDeviceName(name)
            onConnected(name)
            onState("连接就绪，发送查询帧…")
            sendQuery()
        }

        @SuppressLint("MissingPermission")
        override fun onCharacteristicWrite(g: BluetoothGatt, characteristic: BluetoothGattCharacteristic, status: Int) {
            // 每次写入后立刻 Read，复刻微信行为
            g.readCharacteristic(characteristic)
        }

        @Suppress("DEPRECATION")
        override fun onCharacteristicChanged(g: BluetoothGatt, characteristic: BluetoothGattCharacteristic) {
            val value = characteristic.value ?: return
            val hex = WaterProtocol.bytesToHex(value)
            onState("收到：$hex")

            if (!gotDeviceStr && hex.length >= 32 && hex.startsWith("6810")) {
                gotDeviceStr = true
                val enc = WaterProtocol.calcEncrypt(hex)
                onState("encrypt = $enc")

                if (pendingOpen) {
                    pendingOpen = false
                    // 对齐微信实测的 200ms 间隔
                    handler.postDelayed({
                        val openFrame = WaterProtocol.buildOpenFrame(reversedName, enc)
                        onState("发送开阀帧：$openFrame")
                        writeHex(g, openFrame)
                    }, 200)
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
        // 强制无响应写入 Write Command
        char.writeType = BluetoothGattCharacteristic.WRITE_TYPE_NO_RESPONSE
        char.value = bytes
        g?.writeCharacteristic(char)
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
