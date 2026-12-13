/* Innoshift K1 Link firmware - shared declarations.  Copyright (c) 2026 Innoshift B.V., MIT License. */
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include "esp_err.h"

#define FW_VERSION      "0.1.0"

/* ---- board: Innoshift K1 Link rev 1 (see hardware/scripts/design.py) ---- */
#define PIN_I2S_MCLK    15
#define PIN_I2S_BCLK    7
#define PIN_I2S_WS      5
#define PIN_I2S_DOUT    4      /* to codec DSDIN  */
#define PIN_I2S_DIN     6      /* from codec ASDOUT */
#define PIN_I2C_SCL     16
#define PIN_I2C_SDA     17
#define PIN_RADIO_UTX   8      /* serial to radio, shares the PTT line: kept high-impedance (programming pass-through not implemented yet) */
#define PIN_RADIO_URX   18
#define PIN_PTT         9      /* high = transmit */
#define PIN_VSENSE      10     /* ADC1 channel 9, supply voltage / 11 */
#define PIN_AUX         11     /* spare input (carrier detect), active low */
#define PIN_PWR_EN      12     /* high = radio supply on */
#define PIN_LED_STATUS  13
#define PIN_LED_TX      14
#define PIN_BOOT        0      /* button to ground */

#define SAMPLE_RATE     16000
#define FRAME_SAMPLES   320    /* 20 ms */

/* ---- settings (stored in NVS) ---- */
typedef struct {
    uint32_t magic;               /* layout version */
    char     ssid[33], wifi_pass[65], hostname[32];
    uint8_t  pw_salt[16], pw_hash[32], sess_key[32];
    bool     pw_set;
    uint16_t tx_timeout_s;        /* longest single transmission */
    uint8_t  rx_gain_db;          /* codec input amplifier: 0, 3 .. 30 dB */
    uint8_t  tx_atten_db;         /* codec output attenuation: 0 (loudest) .. 40 dB */
    uint8_t  squelch;             /* 0 = always stream; else level (0..100) above which received audio is streamed */
    bool     power_control;       /* the radio is powered through the switched 12 V output */
    bool     power_at_boot;       /* switch the radio on when the device starts */
} settings_t;
extern settings_t g_set;
esp_err_t settings_load(void);
esp_err_t settings_save(void);
void      settings_factory_reset(void);
void      settings_set_password(const char *pw);
bool      settings_check_password(const char *pw);
void      settings_session_token(char out[65]);          /* hex, changes with the password */

/* ---- radio control ---- */
void  radio_init(void);
bool  radio_ptt_get(void);
void  radio_ptt_set(bool on);
bool  radio_power_get(void);
void  radio_power_set(bool on);
float radio_supply_volts(void);
bool  radio_aux_active(void);
void  led_status(bool on);
bool  boot_button_pressed(void);

/* ---- audio ---- */
esp_err_t audio_init(void);
void      audio_apply_gains(void);
size_t    audio_tx_write(const int16_t *pcm, size_t samples);   /* queue audio for transmission (played only while PTT is on) */
int       audio_rx_level(void);                                  /* 0..100 */
bool      audio_receiving(void);
bool      audio_ok(void);
typedef void (*audio_rx_cb_t)(const int16_t *pcm, size_t samples);
void      audio_set_rx_callback(audio_rx_cb_t cb);

/* ---- TLS certificate ---- */
esp_err_t tls_get_cert(char **cert_pem, char **key_pem);        /* creates a key and self-signed certificate on first use */

/* ---- web ---- */
esp_err_t web_start(void);            /* https server: page, login, settings, websocket */
esp_err_t web_start_setup(void);      /* plain http server for first-time setup (access-point mode) */
void      web_poll(void);             /* call every 20 ms: transmit watchdogs, status broadcast */
int       web_clients(void);
