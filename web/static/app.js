// ดึงข้อมูล JSON จาก API
async function getJSON(url) {
  const response = await fetch(url);
  const data = await response.json();
  return data;
}

function statusText(status) {
  if (status === "new") {
    return "ใหม่";
  } else if (status === "confirmed") {
    return "ล้มจริง";
  } else {
    return "แจ้งเตือนผิด";
  }
}

// แปลงเวลา "2026-11-16T14:03:22" เป็นแบบไทย
function formatTime(timestamp) {
  const date = new Date(timestamp);
  return date.toLocaleString("th-TH");
}
// ค่าที่เป็น null ให้แสดงเป็น -
function showValue(value) {
  if (value === null) {
    return "-";
  }
  return value;
}