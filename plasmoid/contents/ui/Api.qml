import QtQuick

QtObject {
    readonly property string baseUrl: "http://127.0.0.1:18742"

    function getJson(path, onSuccess, onError) {
        var xhr = new XMLHttpRequest()
        xhr.open("GET", baseUrl + path)
        xhr.onreadystatechange = function() {
            if (xhr.readyState !== XMLHttpRequest.DONE) return
            if (xhr.status >= 200 && xhr.status < 300) {
                try {
                    onSuccess(JSON.parse(xhr.responseText))
                } catch (e) {
                    if (onError) onError("Parse error: " + e)
                }
            } else {
                if (onError) onError("HTTP " + xhr.status)
            }
        }
        xhr.send()
    }

    function postJson(path, body, onSuccess, onError) {
        var xhr = new XMLHttpRequest()
        xhr.open("POST", baseUrl + path)
        xhr.setRequestHeader("Content-Type", "application/json")
        xhr.onreadystatechange = function() {
            if (xhr.readyState !== XMLHttpRequest.DONE) return
            if (xhr.status >= 200 && xhr.status < 300) {
                try {
                    onSuccess(JSON.parse(xhr.responseText))
                } catch (e) {
                    if (onError) onError("Parse error: " + e)
                }
            } else {
                if (onError) onError("HTTP " + xhr.status)
            }
        }
        xhr.send(JSON.stringify(body || {}))
    }
}
