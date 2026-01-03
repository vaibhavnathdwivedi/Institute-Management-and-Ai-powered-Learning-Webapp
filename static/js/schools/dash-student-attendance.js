// THT/static/js/schools/dash-student-attendance.js

document.addEventListener('DOMContentLoaded', () => {
  const notifyBtn = document.getElementById('sdbNotifyBtn');
  const clearNotifyBtn = document.getElementById('sdbClearNotifyBtn');
  const notificationMessage = document.getElementById('sdbNotificationMessage');

  if (!notifyBtn) return;

  let isVisible = false;

  const setButtonState = (nextLabel, isActive) => {
    notifyBtn.querySelector('span').textContent = nextLabel;
    notifyBtn.setAttribute('aria-pressed', isActive ? 'true' : 'false');
    notifyBtn.classList.toggle('is-active', isActive);
  };

  const toggleNotification = () => {
    if (isVisible) {
      notificationMessage.style.display = 'none';
      notificationMessage.setAttribute('aria-hidden', 'true');
      clearNotifyBtn.disabled = true;
      setButtonState('Show notification', false);
      isVisible = false;
      return;
    }

    setButtonState('Hide notification', true);
    notifyBtn.classList.add('is-loading');

    const month = new Date().getMonth() + 1;
    fetch(`/api/get-attendance?month=${month}`)
      .then(response => response.json())
      .then(data => {
        if (data.status === 200 && data.data.latest_status) {
          const { latest_status, last_marked_at } = data.data;
          const message = `You have been marked <strong>${latest_status}</strong> at ${last_marked_at}.`;
          notificationMessage.innerHTML = message;
        } else {
          notificationMessage.innerHTML = 'No recent attendance record found.';
        }
        notificationMessage.style.display = 'block';
        notificationMessage.setAttribute('aria-hidden', 'false');
        clearNotifyBtn.disabled = false;
        isVisible = true;
      })
      .catch(() => {
        notificationMessage.innerHTML = 'We couldn&#39;t retrieve your attendance right now. Try again shortly.';
        notificationMessage.style.display = 'block';
        notificationMessage.setAttribute('aria-hidden', 'false');
        clearNotifyBtn.disabled = false;
        isVisible = true;
      })
      .finally(() => {
        notifyBtn.classList.remove('is-loading');
      });
  };

  notifyBtn.addEventListener('click', toggleNotification);

  clearNotifyBtn.addEventListener('click', () => {
    notificationMessage.style.display = 'none';
    notificationMessage.setAttribute('aria-hidden', 'true');
    clearNotifyBtn.disabled = true;
    setButtonState('Show notification', false);
    isVisible = false;
  });

  // Initialize state for screen readers
  notifyBtn.setAttribute('aria-pressed', 'false');
  notificationMessage.setAttribute('aria-hidden', 'true');
});
