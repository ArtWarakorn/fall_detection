let lastId = null;  // id ล่าสุดที่แจ้งเตือนไปแล้ว (null = ยังไม่รู้)

// หา id เริ่มต้น จะได้ไม่เตือนการล้มเก่าซ้ำ
async function setupLastId() {
  const events = await getJSON("/api/events?limit=1");  // การล้มล่าสุด 1 รายการ
  let newestId = 0;
  if (events.length > 0) {
    newestId = events[0].id;
  }

  // sessionStorage จำค่าไว้ตอนเปลี่ยนหน้า (ปิดแท็บแล้วหาย)
  const saved = sessionStorage.getItem("lastId");
  if (saved !== null && Number(saved) <= newestId) {
    lastId = Number(saved);
  } else {
    lastId = newestId;  // เพิ่งเปิดเว็บ หรือข้อมูลเก่าถูกล้างไปแล้ว
  }
  sessionStorage.setItem("lastId", lastId);
}

async function checkAlerts() {
  if (lastId === null) {
    await setupLastId();
  }

  const falls = await getJSON("/api/alerts?after_id=" + lastId);

  for (const fall of falls) {
    showAlert(fall);
    if (fall.id > lastId) {
      lastId = fall.id;
      sessionStorage.setItem("lastId", lastId);
    }
  }
}

function showAlert(fall) {
  const bar = document.getElementById("alert-bar");
  bar.innerHTML = `⚠️ มีคนล้ม! เวลา ${formatTime(fall.timestamp)} <a href="/events/${fall.id}">ดู</a>`;
  bar.hidden = false;
}

// ถามทันทีที่หน้าเว็บพร้อม
document.addEventListener("DOMContentLoaded", checkAlerts);

// แล้วถามทุก 3000 มิลลิวินาที = 3 วินาที
setInterval(checkAlerts, 3000);
