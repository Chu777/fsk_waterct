package com.example.waterctl68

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
