#include <Arduino.h>
#include <ArduinoJson.h>
#include <WiFi.h>
#include <SPI.h>
#include <SD.h>
#include <esp_event.h>
#include <esp_system.h>
#include <mqtt_client.h>
#include <atomic>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>

#if defined(HIDRICO_COMPILE_CHECK)
// Compile-only fixture: not provisioned, never flash this environment.
#define HIDRICO_DEVICE_UID "COMPILE-CHECK"
#define HIDRICO_WIFI_SSID "compile-check"
#define HIDRICO_WIFI_PASSWORD "not-a-credential"
#define HIDRICO_MQTT_HOST "broker.invalid"
#define HIDRICO_MQTT_PORT 8883
#define HIDRICO_MQTT_USER "compile-check"
#define HIDRICO_MQTT_PASSWORD "not-a-credential"
#define HIDRICO_MQTT_CA_PEM "invalid-certificate-compile-only"
#elif __has_include("secrets.h")
#include "secrets.h"
#else
#define HIDRICO_DEVICE_UID ""
#define HIDRICO_WIFI_SSID ""
#define HIDRICO_WIFI_PASSWORD ""
#define HIDRICO_MQTT_HOST ""
#define HIDRICO_MQTT_PORT 8883
#define HIDRICO_MQTT_USER ""
#define HIDRICO_MQTT_PASSWORD ""
#define HIDRICO_MQTT_CA_PEM ""
#endif

namespace {
constexpr uint32_t kPublishIntervalMs = 10000;
constexpr uint32_t kRetryIntervalMs = 30000;
constexpr size_t kMaxPayloadBytes = 4096;
constexpr size_t kMaxAckBytes = 1024;
constexpr char kOrigin[] = "real";
#ifndef HIDRICO_SPOOL_MAX_MESSAGES
#define HIDRICO_SPOOL_MAX_MESSAGES 60480
#endif
#ifndef HIDRICO_SPOOL_MAX_BYTES
#define HIDRICO_SPOOL_MAX_BYTES 268435456
#endif
constexpr int kSdClockPin = 12;
constexpr int kSdMisoPin = 13;
constexpr int kSdMosiPin = 11;
constexpr int kSdChipSelectPin = 10;
constexpr char kSpoolPath[] = "/telemetry.jsonl";
constexpr char kSpoolTempPath[] = "/telemetry.tmp";
constexpr char kSpoolBackupPath[] = "/telemetry.bak";
constexpr char kCursorPath[] = "/telemetry.cursor";
constexpr char kCursorTempPath[] = "/cursor.tmp";
constexpr char kCursorBackupPath[] = "/cursor.bak";
constexpr size_t kCompactAfterBytes = 1048576;

esp_mqtt_client_handle_t mqtt = nullptr;
String bootId;
String pendingPayload;
String pendingSequence;
String pendingBootId;
String ackTopic;
String telemetryTopic;
String incomingTopic;
String incomingPayload;
uint64_t sequenceNumber = 0;
uint32_t lastPublishMs = 0;
uint32_t lastNewMessageMs = 0;
uint32_t lastWifiAttemptMs = 0;
std::atomic<bool> brokerConnected{false};
bool pendingApplicationAckReceived = false;  // Owned exclusively by loop().
struct AckEnvelope { size_t length; char payload[kMaxAckBytes + 1]; };
QueueHandle_t ackQueue = nullptr;
bool spoolReady = false;
bool spoolBlocked = false;
size_t spoolMessages = 0;
bool spoolTailComplete = true;
uint32_t spoolHeadOffset = 0;

bool readBoundedLine(File& input, String& line, size_t limit) {
  line = "";
  while (input.available()) {
    const int value = input.read();
    if (value < 0) return false;
    if (value == '\n') return true;
    if (line.length() >= limit) return false;
    line += static_cast<char>(value);
  }
  return false;  // A truncated record is never a complete envelope.
}

bool recoverCursorFiles() {
  if (!SD.exists(kCursorPath) && SD.exists(kCursorBackupPath)) {
    if (!SD.rename(kCursorBackupPath, kCursorPath)) return false;
  }
  if (SD.exists(kCursorPath) && SD.exists(kCursorBackupPath)) SD.remove(kCursorBackupPath);
  if (SD.exists(kCursorTempPath)) SD.remove(kCursorTempPath);
  return true;
}

bool readCursor() {
  spoolHeadOffset = 0;
  if (!SD.exists(kCursorPath)) {
    File cursor = SD.open(kCursorPath, FILE_WRITE);
    if (!cursor) return false;
    const size_t written = cursor.println("0");
    cursor.flush();
    cursor.close();
    return written == 3;
  }
  File cursor = SD.open(kCursorPath, FILE_READ);
  if (!cursor) return false;
  String value;
  const bool complete = readBoundedLine(cursor, value, 12);
  cursor.close();
  value.trim();
  if (!complete || value.isEmpty()) return false;
  for (size_t i = 0; i < value.length(); ++i) if (value[i] < '0' || value[i] > '9') return false;
  char* end = nullptr;
  const unsigned long parsed = strtoul(value.c_str(), &end, 10);
  if (!end || *end != '\0' || parsed > UINT32_MAX) return false;
  spoolHeadOffset = static_cast<uint32_t>(parsed);
  return true;
}

bool saveCursor(uint32_t offset) {
  SD.remove(kCursorTempPath);
  File temp = SD.open(kCursorTempPath, FILE_WRITE);
  if (!temp) return false;
  const size_t written = temp.println(offset);
  temp.flush();
  temp.close();
  if (written != String(offset).length() + 2) { SD.remove(kCursorTempPath); return false; }
  File verify = SD.open(kCursorTempPath, FILE_READ);
  String stored;
  const bool complete = verify && readBoundedLine(verify, stored, 12);
  if (verify) verify.close();
  stored.trim();
  if (!complete || stored != String(offset)) { SD.remove(kCursorTempPath); return false; }
  if (SD.exists(kCursorBackupPath)) SD.remove(kCursorBackupPath);
  if (SD.exists(kCursorPath) && !SD.rename(kCursorPath, kCursorBackupPath)) {
    SD.remove(kCursorTempPath); return false;
  }
  if (!SD.rename(kCursorTempPath, kCursorPath)) {
    if (SD.exists(kCursorBackupPath)) SD.rename(kCursorBackupPath, kCursorPath);
    return false;
  }
  if (SD.exists(kCursorBackupPath)) SD.remove(kCursorBackupPath);
  spoolHeadOffset = offset;
  return true;
}

bool recoverSpoolFiles() {
  if (!SD.exists(kSpoolPath) && SD.exists(kSpoolBackupPath)) {
    if (!SD.rename(kSpoolBackupPath, kSpoolPath)) return false;
  }
  if (SD.exists(kSpoolPath) && SD.exists(kSpoolBackupPath)) {
    File mainFile = SD.open(kSpoolPath, FILE_READ);
    const size_t mainSize = mainFile ? mainFile.size() : 0;
    if (mainFile) mainFile.close();
    if (spoolHeadOffset > mainSize) {
      SD.remove(kSpoolPath);
      if (!SD.rename(kSpoolBackupPath, kSpoolPath)) return false;
    } else SD.remove(kSpoolBackupPath);
  }
  if (SD.exists(kSpoolTempPath)) SD.remove(kSpoolTempPath);
  return true;
}

bool initializeSpool() {
  SPI.begin(kSdClockPin, kSdMisoPin, kSdMosiPin, kSdChipSelectPin);
  if (!SD.begin(kSdChipSelectPin) || !recoverCursorFiles() || !readCursor() || !recoverSpoolFiles()) return false;
  if (!SD.exists(kSpoolPath)) {
    File empty = SD.open(kSpoolPath, FILE_WRITE);
    if (!empty) return false;
    empty.flush();
    empty.close();
  }
  File spool = SD.open(kSpoolPath, FILE_READ);
  if (!spool) return false;
  if (spoolHeadOffset > spool.size() ||
      (spoolHeadOffset > 0 && (!spool.seek(spoolHeadOffset - 1) || spool.read() != '\n')) ||
      !spool.seek(spoolHeadOffset)) { spool.close(); return false; }
  spoolMessages = 0;
  while (spool.available()) if (spool.read() == '\n') ++spoolMessages;
  const size_t size = spool.size();
  spoolTailComplete = size == 0 || (spool.seek(size - 1) && spool.read() == '\n');
  spool.close();
  return true;
}

bool spoolAppend(const String& payload) {
  if (!spoolReady || spoolBlocked || !spoolTailComplete || payload.isEmpty() || payload.indexOf('\n') >= 0) return false;
  File input = SD.open(kSpoolPath, FILE_READ);
  if (!input || input.size() < spoolHeadOffset || input.size() - spoolHeadOffset + payload.length() + 2 > HIDRICO_SPOOL_MAX_BYTES) {
    if (input) input.close();
    return false;
  }
  input.close();
  if (spoolMessages >= HIDRICO_SPOOL_MAX_MESSAGES) return false;
  File output = SD.open(kSpoolPath, FILE_APPEND);
  if (!output) return false;
  const size_t written = output.println(payload);
  output.flush();
  output.close();
  const bool saved = written == payload.length() + 2;
  if (saved) ++spoolMessages;
  else spoolTailComplete = false;
  return saved;
}

bool loadSpoolHead() {
  pendingPayload = "";
  pendingSequence = "";
  pendingBootId = "";
  if (!spoolReady) return false;
  File input = SD.open(kSpoolPath, FILE_READ);
  if (!input) { spoolBlocked = true; return false; }
  if (input.size() <= spoolHeadOffset) { input.close(); return false; }
  if (!input.seek(spoolHeadOffset)) { input.close(); spoolBlocked = true; return false; }
  String line;
  const bool complete = readBoundedLine(input, line, kMaxPayloadBytes);
  input.close();
  line.trim();
  if (!complete || line.isEmpty()) { spoolBlocked = true; return false; }
  JsonDocument document;
  if (deserializeJson(document, line)) { spoolBlocked = true; return false; }
  const char* uid = document["uid"] | "";
  const char* boot = document["boot_id"] | "";
  const char* sequence = document["secuencia"] | "";
  if (strcmp(uid, HIDRICO_DEVICE_UID) != 0 || !*boot || !*sequence) { spoolBlocked = true; return false; }
  pendingPayload = line;
  pendingBootId = boot;
  pendingSequence = sequence;
  return true;
}

bool spoolRemoveHead() {
  if (!spoolReady || spoolBlocked || pendingPayload.isEmpty()) return false;
  File input = SD.open(kSpoolPath, FILE_READ);
  if (!input) return false;
  if (!input.seek(spoolHeadOffset)) { input.close(); return false; }
  String first;
  const bool complete = readBoundedLine(input, first, kMaxPayloadBytes);
  const uint32_t nextOffset = input.position();
  input.close();
  first.trim();
  // Never apply an old receipt to a different durable record.
  if (!complete || first != pendingPayload || nextOffset <= spoolHeadOffset) { spoolBlocked = true; return false; }
  if (!saveCursor(nextOffset)) { spoolBlocked = true; return false; }
  // The acknowledgement is committed. Maintenance failure must not retain the
  // old in-flight identity, otherwise a duplicate receipt could skip a record.
  if (spoolMessages > 0) --spoolMessages;
  File remaining = SD.open(kSpoolPath, FILE_READ);
  if (!remaining) { spoolBlocked = true; return true; }
  const size_t remainingSize = remaining.size();
  spoolTailComplete = remainingSize == spoolHeadOffset || (remaining.seek(remainingSize - 1) && remaining.read() == '\n');
  if (spoolHeadOffset >= kCompactAfterBytes && spoolHeadOffset > remainingSize - spoolHeadOffset) {
    SD.remove(kSpoolTempPath);
    File source = SD.open(kSpoolPath, FILE_READ);
    File compacted = SD.open(kSpoolTempPath, FILE_WRITE);
    bool copied = source && compacted && source.seek(spoolHeadOffset);
    while (copied && source.available()) {
      const int value = source.read();
      if (value < 0 || compacted.write(static_cast<uint8_t>(value)) != 1) copied = false;
    }
    if (compacted) { compacted.flush(); compacted.close(); }
    if (source) source.close();
    remaining.close();
    if (!copied || !SD.rename(kSpoolPath, kSpoolBackupPath) || !SD.rename(kSpoolTempPath, kSpoolPath)) {
      if (!SD.exists(kSpoolPath) && SD.exists(kSpoolBackupPath)) SD.rename(kSpoolBackupPath, kSpoolPath);
      spoolBlocked = true;
      return true;
    }
    if (!saveCursor(0)) {
      SD.remove(kSpoolPath);
      SD.rename(kSpoolBackupPath, kSpoolPath);
      spoolBlocked = true;
      return true;
    }
    SD.remove(kSpoolBackupPath);
  }
  else remaining.close();
  return true;
}

String makeBootId() {
  uint8_t bytes[16];
  esp_fill_random(bytes, sizeof(bytes));
  char value[37];
  snprintf(value, sizeof(value),
           "%02x%02x%02x%02x-%02x%02x-%02x%02x-%02x%02x-%02x%02x%02x%02x%02x%02x",
           bytes[0], bytes[1], bytes[2], bytes[3], bytes[4], bytes[5], bytes[6], bytes[7],
           bytes[8], bytes[9], bytes[10], bytes[11], bytes[12], bytes[13], bytes[14], bytes[15]);
  return String(value);
}

bool configurationReady() {
  return strlen(HIDRICO_DEVICE_UID) > 0 && strlen(HIDRICO_WIFI_SSID) > 0 &&
         strlen(HIDRICO_MQTT_HOST) > 0 && strlen(HIDRICO_MQTT_CA_PEM) > 0 &&
         strlen(HIDRICO_MQTT_USER) > 0 && strlen(HIDRICO_MQTT_PASSWORD) > 0;
}

void addUnavailableReading(JsonArray readings, const char* channel, const char* magnitude,
                           const char* error) {
  JsonObject reading = readings.add<JsonObject>();
  reading["canal"] = channel;
  reading["magnitud"] = magnitude;
  reading["valor"] = nullptr;
  reading["calidad"] = "sin_dato";
  reading["error_codigo"] = error;
  reading["contador_epoch"] = nullptr;
}

void clearPendingAfterApplicationAck(const char* topic, const char* payload, size_t length) {
  if (ackTopic != topic || length == 0 || length > kMaxAckBytes) return;
  JsonDocument ack;
  if (deserializeJson(ack, payload, length)) return;
  const char* uid = ack["uid"] | "";
  const char* ackBoot = ack["boot_id"] | "";
  const char* sequence = ack["secuencia"] | "";
  const char* state = ack["estado"] | "";
  const char* messageId = ack["mensaje_id"] | "";
  const char* receivedAt = ack["recibido_en"] | "";
  const bool accepted = strcmp(state, "persistido") == 0 || strcmp(state, "duplicado") == 0;
  bool validMessageId = strlen(messageId) > 0 && strlen(messageId) <= 20 && messageId[0] != '0';
  for (const char* digit = messageId; validMessageId && *digit; ++digit) {
    validMessageId = *digit >= '0' && *digit <= '9';
  }
  const bool validAck = ack["schema_version"] == 1 && validMessageId &&
                        strlen(receivedAt) >= 20 && receivedAt[strlen(receivedAt) - 1] == 'Z';
  if (accepted && validAck && pendingPayload.length() > 0 && strcmp(uid, HIDRICO_DEVICE_UID) == 0 &&
      pendingBootId == ackBoot && pendingSequence == sequence) {
    pendingApplicationAckReceived = true;
  }
  // A rejected message is retained for diagnosis/retry; transport PUBACK alone
  // never clears a message that the application has not persisted.
}

void onMqttEvent(void*, esp_event_base_t, int32_t eventId, void* eventData) {
  auto* event = static_cast<esp_mqtt_event_handle_t>(eventData);
  switch (eventId) {
    case MQTT_EVENT_CONNECTED:
      brokerConnected = true;
      esp_mqtt_client_subscribe(mqtt, ackTopic.c_str(), 1);
      Serial.println("MQTT TLS connected; subscribed to application receipts at QoS 1");
      break;
    case MQTT_EVENT_DISCONNECTED:
      brokerConnected = false;
      incomingTopic = "";
      incomingPayload = "";
      Serial.println("MQTT disconnected; pending message retained in RAM");
      break;
    case MQTT_EVENT_PUBLISHED:
      Serial.printf("broker PUBACK msg_id=%d; waiting for application receipt\n", event->msg_id);
      break;
    case MQTT_EVENT_DATA: {
      if (event->total_data_len <= 0 || event->total_data_len > static_cast<int>(kMaxAckBytes)) {
        incomingTopic = "";
        incomingPayload = "";
        break;
      }
      if (event->current_data_offset == 0) {
        incomingTopic = String(event->topic, event->topic_len);
        incomingPayload = "";
      }
      if (event->current_data_offset != static_cast<int>(incomingPayload.length()) ||
          incomingPayload.length() + event->data_len > kMaxAckBytes) {
        incomingTopic = "";
        incomingPayload = "";
        break;
      }
      incomingPayload.concat(event->data, event->data_len);
      if (event->current_data_offset + event->data_len == event->total_data_len) {
        if (incomingTopic == ackTopic && ackQueue != nullptr) {
          AckEnvelope receipt{};
          receipt.length = incomingPayload.length();
          memcpy(receipt.payload, incomingPayload.c_str(), receipt.length);
          // Dropping a receipt when full only causes an idempotent retry.
          xQueueSend(ackQueue, &receipt, 0);
        }
        incomingTopic = "";
        incomingPayload = "";
      }
      break;
    }
    case MQTT_EVENT_ERROR:
      brokerConnected = false;
      Serial.println("MQTT transport error; check broker, credentials and trusted CA");
      break;
    default:
      break;
  }
}

bool connectNetwork() {
  const uint32_t now = millis();
  if (WiFi.status() != WL_CONNECTED &&
      (lastWifiAttemptMs == 0 || now - lastWifiAttemptMs >= 15000)) {
    WiFi.mode(WIFI_STA);
    WiFi.begin(HIDRICO_WIFI_SSID, HIDRICO_WIFI_PASSWORD);
    lastWifiAttemptMs = now == 0 ? 1 : now;
  }
  return WiFi.status() == WL_CONNECTED;
}

void createPendingMessage() {
  JsonDocument document;
  document["schema_version"] = 1;
  document["uid"] = HIDRICO_DEVICE_UID;
  document["boot_id"] = bootId;
  const String capturedSequence = String(sequenceNumber++);
  document["secuencia"] = capturedSequence;
  document["tipo"] = "telemetria";
  document["capturado_en"] = nullptr;
  document["reloj_valido"] = false;
  document["origen"] = kOrigin;
  JsonArray readings = document["lecturas"].to<JsonArray>();

  // Safe commissioning shell: do not fabricate sensor values. Replace these
  // readings only when physical drivers and calibration have been verified.
  addUnavailableReading(readings, "caudal", "caudal_lmin", "driver_no_configurado");
  addUnavailableReading(readings, "nivel", "nivel_cm", "driver_no_configurado");
  addUnavailableReading(readings, "presion", "presion_kpa", "driver_no_configurado");
  addUnavailableReading(readings, "ph", "ph", "driver_no_configurado");
  addUnavailableReading(readings, "turbidez", "turbidez_ntu", "driver_no_configurado");

  char payload[kMaxPayloadBytes];
  const size_t payloadSize = serializeJson(document, payload, sizeof(payload));
  if (payloadSize == 0 || payloadSize >= sizeof(payload)) {
    Serial.println("telemetry serialization failed");
    return;
  }
  const String serialized(payload, payloadSize);
  if (!spoolAppend(serialized)) {
    Serial.println("telemetry spool full or write failed; sample not acknowledged");
    return;
  }
  if (pendingPayload.isEmpty()) loadSpoolHead();
}

void publishPendingMessage() {
  if (!brokerConnected || pendingPayload.isEmpty()) return;
  const int messageId = esp_mqtt_client_publish(mqtt, telemetryTopic.c_str(), pendingPayload.c_str(),
                                                 pendingPayload.length(), 1, 0);
  lastPublishMs = millis();
  if (messageId < 0) Serial.println("QoS 1 telemetry enqueue failed");
  else Serial.printf("telemetry queued qos=1 seq=%s msg_id=%d\n", pendingSequence.c_str(), messageId);
}
}  // namespace

void setup() {
  Serial.begin(115200);
  delay(200);
  bootId = makeBootId();
  spoolReady = initializeSpool();
  if (!spoolReady) Serial.println("microSD spool unavailable; MQTT remains disabled to avoid volatile-only telemetry");
  else if (loadSpoolHead()) Serial.printf("recovered queued telemetry seq=%s from durable spool\n", pendingSequence.c_str());
  else if (spoolBlocked) Serial.println("microSD spool head is corrupt or belongs to another device; refusing to append or transmit");
  if (!configurationReady()) {
    Serial.println("firmware not provisioned: provide local secrets.h and trusted CA");
    return;
  }
  if (!spoolReady || spoolBlocked) {
    delay(1000);
    return;
  }
  telemetryTopic = String("hidrico/v1/dispositivos/") + HIDRICO_DEVICE_UID + "/telemetria";
  ackTopic = String("hidrico/v1/dispositivos/") + HIDRICO_DEVICE_UID + "/recepcion";
  ackQueue = xQueueCreate(4, sizeof(AckEnvelope));
  if (ackQueue == nullptr) { spoolBlocked = true; return; }
  Serial.printf("HidroSense firmware boot_id=%s origin=%s\n", bootId.c_str(), kOrigin);
}

void loop() {
  if (!configurationReady() || !spoolReady || spoolBlocked || ackQueue == nullptr) {
    delay(1000);
    return;
  }
  const uint32_t now = millis();
  if (now - lastNewMessageMs >= kPublishIntervalMs) {
    lastNewMessageMs = now;
    createPendingMessage();
  }
  if (spoolBlocked) return;
  if (!connectNetwork()) {
    delay(20);
    return;
  }
  if (mqtt == nullptr) {
    esp_mqtt_client_config_t config = {};
    config.host = HIDRICO_MQTT_HOST;
    config.port = HIDRICO_MQTT_PORT;
    config.transport = MQTT_TRANSPORT_OVER_SSL;
    config.client_id = HIDRICO_DEVICE_UID;
    config.username = HIDRICO_MQTT_USER;
    config.password = HIDRICO_MQTT_PASSWORD;
    config.cert_pem = HIDRICO_MQTT_CA_PEM;
    config.protocol_ver = MQTT_PROTOCOL_V_3_1_1;
    config.keepalive = 30;
    config.disable_clean_session = 1;
    config.buffer_size = kMaxPayloadBytes;
    mqtt = esp_mqtt_client_init(&config);
    if (mqtt == nullptr || esp_mqtt_client_register_event(mqtt, MQTT_EVENT_ANY, onMqttEvent, nullptr) != ESP_OK ||
        esp_mqtt_client_start(mqtt) != ESP_OK) {
      mqtt = nullptr;
      Serial.println("MQTT TLS client initialization failed");
      delay(3000);
      return;
    }
  }
  AckEnvelope receipt{};
  while (xQueueReceive(ackQueue, &receipt, 0) == pdTRUE) {
    clearPendingAfterApplicationAck(ackTopic.c_str(), receipt.payload, receipt.length);
    if (pendingApplicationAckReceived) break;
  }
  if (pendingApplicationAckReceived) {
    pendingApplicationAckReceived = false;
    if (spoolRemoveHead()) {
      pendingPayload = "";
      pendingSequence = "";
      pendingBootId = "";
      Serial.println("application ack matched; durable queue head released");
      if (!spoolBlocked) loadSpoolHead();
    } else Serial.println("application ack matched but durable queue update failed; retaining message");
  }
  if (spoolBlocked) return;
  // Re-send the exact same envelope after missing application receipt. Backend
  // idempotence must return `duplicado`; PUBACK is not enough to release it.
  if (!pendingPayload.isEmpty() && (lastPublishMs == 0 || now - lastPublishMs >= kRetryIntervalMs)) {
    publishPendingMessage();
  }
  delay(20);
}
