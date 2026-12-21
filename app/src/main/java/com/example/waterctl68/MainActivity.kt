package com.example.waterctl68

import android.Manifest
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.widget.ArrayAdapter
import android.widget.Button
import android.widget.ListView
import android.widget.TextView
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat

class MainActivity : AppCompatActivity() {

    private lateinit var ble: WaterBleManager
    private lateinit var status: TextView
    private lateinit var deviceList: ListView
    private val deviceMap = mutableMapOf<String, String>()
    private val adapter: ArrayAdapter<String> by lazy {
        ArrayAdapter(this, android.R.layout.simple_list_item_1, mutableListOf())
    }

    private val permLauncher = registerForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) { _ -> ble.startScan() }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)

        status = findViewById(R.id.status)
        deviceList = findViewById(R.id.deviceList)
        deviceList.adapter = adapter

        ble = WaterBleManager(
            context = this,
            onState = { msg -> runOnUiThread { status.text = msg } },
            onDeviceFound = { name, address ->
                runOnUiThread {
                    if (!deviceMap.containsKey(address)) {
                        deviceMap[address] = name
                        adapter.add("$name ($address)")
                    }
                }
            },
            onConnected = { name ->
                runOnUiThread {
                    status.text = "已连接：$name"
                }
            }
        )

        deviceList.setOnItemClickListener { _, _, position, _ ->
            val entry = adapter.getItem(position)
            if (entry != null) {
                val address = entry.substringAfter("(").substringBefore(")")
                ble.connectTo(address)
            }
        }

        findViewById<Button>(R.id.btnConnect).setOnClickListener {
            if (needPermissions()) {
                permLauncher.launch(arrayOf(
                    Manifest.permission.BLUETOOTH_SCAN,
                    Manifest.permission.BLUETOOTH_CONNECT
                ))
            } else {
                deviceMap.clear()
                adapter.clear()
                ble.startScan()
            }
        }

        findViewById<Button>(R.id.btnOpen).setOnClickListener { ble.open() }
        findViewById<Button>(R.id.btnClose).setOnClickListener { ble.close() }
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
