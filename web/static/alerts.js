let lastId = 0;  // id ล่าสุดที่แจ้งเตือนไปแล้ว

async function checkAlerts() {
  const falls = await getJSON("/api/alerts?after_id=" + lastId);

  for (const fall of falls) {
    showAlert(fall);
    if (fall.id > lastId) {
      lastId = fall.id;
    }
  }
}

function showAlert(fall) {
  const bar = document.getElementById("alert-bar");
  bar.innerHTML = `⚠️ มีคนล้ม! เวลา ${formatTime(fall.timestamp)} <a href="/events/${fall.id}">ดู</a>`;
  bar.hidden = false;
}

// ถามทุก 3000 มิลลิวินาที = 3 วินาที
setInterval(checkAlerts, 3000);