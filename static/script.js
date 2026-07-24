// function sendCommand(command) {
//     let xhr = new XMLHttpRequest();
//     xhr.open("GET", `/command?cmd=${command}`, true);
//     xhr.send();
// }

// function getObstacleStatus() {
//     let xhr = new XMLHttpRequest();
//     xhr.onreadystatechange = function() {
//         if (xhr.readyState === 4 && xhr.status === 200) {
//             let status = xhr.responseText;
//             console.log(status);
//             document.getElementById("statusText").innerHTML = "Status: " + status;
//             updateSensorStatus(status);
//         } else if (xhr.readyState === 4) {
//             console.error("Error with XHR Request");
//         }
//     }
//     xhr.open("GET", "/status", true);
//     xhr.send();
// }

// function updateSensorStatus(status) {
//     let leftSensor = document.getElementById("leftSensor");
//     let centerSensor = document.getElementById("centerSensor");
//     let rightSensor = document.getElementById("rightSensor");

//     leftSensor.style.backgroundColor = (status[0] === '1') ? 'red' : 'green';
//     centerSensor.style.backgroundColor = (status[1] === '1') ? 'red' : 'green';
//     rightSensor.style.backgroundColor = (status[2] === '1') ? 'red' : 'green';
// }

// window.onload = function() {
//     getObstacleStatus();
// };

// setInterval(getObstacleStatus, 1000);

// 탭 전환 및 시스템 모드 변경 함수
function switchTab(mode) {
    // 모든 탭 버튼과 패널의 active 클래스 제거
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    document.querySelectorAll('.panel').forEach(panel => panel.classList.remove('active'));

    // 선택한 모드 활성화 및 백엔드로 모드 전송
    if (mode === 'auto') {
        event.target.classList.add('active');
        document.getElementById('autoPanel').classList.add('active');
        setSystemMode('AUTO');
    } else if (mode === 'manual') {
        event.target.classList.add('active');
        document.getElementById('manualPanel').classList.add('active');
        setSystemMode('MANUAL');
    } else if (mode === 'ui') {
        event.target.classList.add('active');
        document.getElementById('uiPanel').classList.add('active');
        setSystemMode('UI_CONTROL');
    }
}

// 파이썬 백엔드로 현재 모드 변경 요청 (fetch 사용)
function setSystemMode(modeName) {
    fetch(`/set_mode?mode=${modeName}`)
        .catch(error => console.error("Mode change error:", error));
}

// UI 컨트롤 모드용 자동차 명령 함수 (fetch 사용)
function sendCommand(command) {
    fetch(`/command?cmd=${command}`)
        .catch(error => console.error("Command error:", error));
}

// 센서 상태 주기적 확인 함수 (fetch 사용)
function getObstacleStatus() {
    fetch('/status')
        .then(response => {
            if (!response.ok) {
                throw new Error("Network response was not ok");
            }
            return response.text();
        })
        .then(status => {
            document.getElementById("statusText").innerHTML = "Status: " + status;
            updateSensorStatus(status);
        })
        .catch(error => console.error("Error with status request:", error));
}

// 센서 불빛 업데이트 (0이면 초록, 1이면 빨강)
function updateSensorStatus(status) {
    let leftSensor = document.getElementById("leftSensor");
    let centerSensor = document.getElementById("centerSensor");
    let rightSensor = document.getElementById("rightSensor");

    if (leftSensor && centerSensor && rightSensor) {
        leftSensor.style.backgroundColor = (status[0] === '1') ? 'red' : 'green';
        centerSensor.style.backgroundColor = (status[1] === '1') ? 'red' : 'green';
        rightSensor.style.backgroundColor = (status[2] === '1') ? 'red' : 'green';
    }
}

// 페이지 로드 시 센서 상태 주기적 갱신 시작 (1초 간격)
window.onload = function() {
    setInterval(getObstacleStatus, 1000);
};