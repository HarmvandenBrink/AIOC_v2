/* Innoshift K1 Link - host test harness: the real web.c and settings.c with a simulated radio and codec.
   Copyright (c) 2026 Innoshift B.V., MIT License.

   Listens on http://127.0.0.1:8080 .  Prints one line per simulated hardware event ("EVENT ..."), which test_web.py reads. */
#include <stdio.h>
#include <string.h>
#include <signal.h>
#include <time.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"
#include "esp_event.h"
#include "k1link.h"

/* ESP-IDF has no esp_timer implementation for the PC: microseconds since start, from the system clock */
int64_t esp_timer_get_time(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (int64_t)ts.tv_sec * 1000000 + ts.tv_nsec / 1000;
}

static volatile bool s_ptt, s_power;
static audio_rx_cb_t s_cb;
static size_t s_tx_samples;

bool  radio_ptt_get(void) { return s_ptt; }
void  radio_ptt_set(bool on)
{
    if (on && !s_ptt) { s_tx_samples = 0; printf("EVENT ptt=1\n"); }
    if (!on && s_ptt) printf("EVENT ptt=0 tx_samples=%u\n", (unsigned)s_tx_samples);
    s_ptt = on;
}
bool  radio_power_get(void) { return s_power; }
void  radio_power_set(bool on) { if (!on) radio_ptt_set(false); if (on != s_power) printf("EVENT power=%d\n", on); s_power = on; }
float radio_supply_volts(void) { return 13.8f; }
bool  radio_aux_active(void) { return false; }

void   audio_apply_gains(void) { printf("EVENT gains rx_gain=%u tx_atten=%u\n", (unsigned)g_set.rx_gain_db, (unsigned)g_set.tx_atten_db); }
size_t audio_tx_write(const int16_t *pcm, size_t samples) { (void)pcm; s_tx_samples += samples; return samples; }
int    audio_rx_level(void) { return 12; }
bool   audio_receiving(void) { return !s_ptt; }
bool   audio_ok(void) { return true; }
void   audio_set_rx_callback(audio_rx_cb_t cb) { s_cb = cb; }

static void fake_radio(void *arg)                       /* 50 frames of "received audio" per second, as the codec task does */
{
    static int16_t frame[FRAME_SAMPLES];
    uint16_t n = 0;
    (void)arg;
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(20));
        for (int i = 0; i < FRAME_SAMPLES; i++) frame[i] = (int16_t)(n++ * 37);
        if (s_cb && !s_ptt) s_cb(frame, FRAME_SAMPLES);
    }
}

void app_main(void)
{
    setvbuf(stdout, NULL, _IOLBF, 0);
    signal(SIGPIPE, SIG_IGN);                           /* on a PC, writing to a connection the other side has closed raises a signal */
    nvs_flash_erase();
    ESP_ERROR_CHECK(nvs_flash_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    ESP_ERROR_CHECK(settings_load());
    strcpy(g_set.ssid, "test \"net\"");                 /* a quote in the name: the settings reply must stay valid JSON */
    settings_set_password("correct horse 1");
    ESP_ERROR_CHECK(settings_save());
    ESP_ERROR_CHECK(web_start());
    xTaskCreate(fake_radio, "radio", 16384, NULL, 5, NULL);
    printf("EVENT ready\n");
    for (;;) { vTaskDelay(pdMS_TO_TICKS(20)); web_poll(); }
}
