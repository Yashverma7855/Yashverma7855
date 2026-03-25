/**
 * Logic Lab — Native macOS Notifications
 * 
 * Sends native notifications for:
 * - New video ready for review
 * - YouTube upload successful
 * - Credits running low (Hypernatural/Sarvam)
 */
const { Notification, app } = require('electron');

function showNotification(title, body, options = {}) {
  if (!Notification.isSupported()) {
    console.log(`[Notification] ${title}: ${body}`);
    return;
  }

  const notification = new Notification({
    title,
    body,
    silent: false,
    icon: options.icon || undefined,
    ...options,
  });

  if (options.onClick) {
    notification.on('click', options.onClick);
  }

  notification.show();
  return notification;
}

// Pre-built notification templates
function notifyVideoReady(videoName) {
  return showNotification(
    '🎬 Video Ready for Review',
    `"${videoName}" has been generated and is waiting in the Review Queue.`,
    { urgency: 'normal' }
  );
}

function notifyUploadSuccess(videoName, youtubeUrl) {
  return showNotification(
    '✅ Upload Successful',
    `"${videoName}" has been uploaded to YouTube as Unlisted.`,
    { urgency: 'normal' }
  );
}

function notifyCreditsLow(service, remaining) {
  return showNotification(
    `⚠️ ${service} Credits Low`,
    `Only ${remaining} credits remaining. Please top up to continue auto-pilot.`,
    { urgency: 'critical' }
  );
}

function notifyGenerationFailed(videoName, error) {
  return showNotification(
    '❌ Generation Failed',
    `"${videoName}" failed: ${error}`,
    { urgency: 'normal' }
  );
}

module.exports = {
  showNotification,
  notifyVideoReady,
  notifyUploadSuccess,
  notifyCreditsLow,
  notifyGenerationFailed,
};
