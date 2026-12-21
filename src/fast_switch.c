/* Gyors előfutár a MiSTer menühöz (a fast_switch.py lefordított változata).
 * Utána a háttérben marad, és a menü helyett ő „nyomja meg” a billentyűket
 * (F9, F12), amiket a menü a /tmp/dosi-dosi-keys csövön küld: így a váltás után
 * nem jelenik meg új bemeneti eszköz, ami a MiSTer-t visszaváltaná a gyári menüre.
 * Bekapcsoláskor elsőként indul: amint a MiSTer menümagja elindul és fogadja a
 * billentyűt, F9-cel átváltja a képet a Linux-képernyőre, és feketére törli,
 * így a gyári menünek alig van ideje megjelenni. Ezredmásodpercek alatt indul,
 * szemben a Pythonnal (hidegen 1,5-2 mp).
 * Fordítás: zig cc -target arm-linux-musleabihf -Os -static -s -o fast_switch fast_switch.c */
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/input.h>
#include <linux/kd.h>
#include <linux/uinput.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#define NAME "dosi-dosi-fast"
#define MARK "/tmp/dosi-dosi-switched"
#define DONE "/tmp/dosi-dosi-fastdone"
#define KEYS "/tmp/dosi-dosi-keys"

static double now(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec / 1e9;
}

static void sleep_ms(int ms) { usleep(ms * 1000); }

static void say(const char *message) {
    char up[32] = "?";
    FILE *f = fopen("/proc/uptime", "r");
    if (f) {
        if (fscanf(f, "%31s", up) != 1) strcpy(up, "?");
        fclose(f);
    }
    printf("[%s s] fast switch: %s\n", up, message);
    fflush(stdout);
}

static int read_line(const char *path, char *buf, size_t size) {
    FILE *f = fopen(path, "r");
    if (!f) return 0;
    if (!fgets(buf, size, f)) { fclose(f); return 0; }
    fclose(f);
    buf[strcspn(buf, "\r\n")] = 0;
    return 1;
}

static void device_name(const char *node, char *buf, size_t size) {
    char path[128];
    snprintf(path, sizeof path, "/sys/class/input/%s/device/name", node);
    if (!read_line(path, buf, size)) buf[0] = 0;
}

static int ours(const char *name) {
    return !strcmp(name, NAME) || !strcmp(name, "dosi-dosi-keyboard") ||
           !strcmp(name, "MiSTer virtual input");
}

/* Megnyitotta-e a MiSTer fő programja a megadott eszközt? */
static int opened_by_mister(const char *node) {
    DIR *proc = opendir("/proc");
    struct dirent *p;
    int found = 0;
    if (!proc) return 0;
    while (!found && (p = readdir(proc))) {
        char path[300], comm[64];
        if (p->d_name[0] < '0' || p->d_name[0] > '9') continue;
        snprintf(path, sizeof path, "/proc/%s/comm", p->d_name);
        if (!read_line(path, comm, sizeof comm) || strcmp(comm, "MiSTer")) continue;
        snprintf(path, sizeof path, "/proc/%s/fd", p->d_name);
        DIR *fds = opendir(path);
        struct dirent *d;
        if (!fds) continue;
        while ((d = readdir(fds))) {
            char link[300], target[300];
            snprintf(link, sizeof link, "%s/%s", path, d->d_name);
            ssize_t n = readlink(link, target, sizeof target - 1);
            if (n > 0) {
                target[n] = 0;
                if (!strcmp(target, node)) { found = 1; break; }
            }
        }
        closedir(fds);
    }
    closedir(proc);
    return found;
}

/* 1: a gyári menü elengedte a kontrollert (Linux-képernyő), 0: lefoglalva
 * tartja (a gyári menü látszik), -1: nincs mit vizsgálni. */
static int released(void) {
    DIR *dir = opendir("/dev/input");
    struct dirent *e;
    int tested = 0;
    if (!dir) return -1;
    while ((e = readdir(dir))) {
        char name[128], path[128];
        if (strncmp(e->d_name, "event", 5)) continue;
        device_name(e->d_name, name, sizeof name);
        if (ours(name)) continue;
        snprintf(path, sizeof path, "/dev/input/%s", e->d_name);
        int fd = open(path, O_RDONLY | O_NONBLOCK);
        if (fd < 0) continue;
        if (ioctl(fd, EVIOCGRAB, 1) == 0) {
            ioctl(fd, EVIOCGRAB, 0);
            close(fd);
            closedir(dir);
            return 1;
        }
        tested = 1;
        close(fd);
    }
    closedir(dir);
    return tested ? 0 : -1;
}

static void blank(void) {
    int tty = open("/dev/tty0", O_RDWR | O_NOCTTY);
    if (tty >= 0) {
        ioctl(tty, KDSETMODE, KD_GRAPHICS); /* a konzol ne írjon a képre */
        close(tty);
    }
    char line[64];
    int stride = 0, w = 0, h = 0;
    if (read_line("/sys/class/graphics/fb0/stride", line, sizeof line)) stride = atoi(line);
    if (read_line("/sys/class/graphics/fb0/virtual_size", line, sizeof line)) sscanf(line, "%d,%d", &w, &h);
    if (stride <= 0 || h <= 0) return;
    int fb = open("/dev/fb0", O_WRONLY);
    if (fb < 0) return;
    char *zeros = calloc(1, stride);
    if (zeros) {
        for (int y = 0; y < h; y++)
            if (write(fb, zeros, stride) != stride) break;
        free(zeros);
    }
    close(fb);
}

/* A kernel 32 bites ARM-on 16 bájtos eseményt vár (32 bites időmezőkkel); a
 * musl 64 bites time_t-je miatt a struct input_event itt nagyobb lenne. */
struct event32 {
    unsigned int sec, usec;
    unsigned short type, code;
    int value;
};

static void emit(int fd, int type, int code, int value);

static void press(int fd, int code) {
    emit(fd, EV_KEY, code, 1);
    emit(fd, EV_SYN, SYN_REPORT, 0);
    sleep_ms(40);
    emit(fd, EV_KEY, code, 0);
    emit(fd, EV_SYN, SYN_REPORT, 0);
}

static void finish(const char *result) {
    if (result) {
        FILE *f = fopen(MARK, "w");
        if (f) { fputs(result, f); fputs("\n", f); fclose(f); }
    }
    FILE *d = fopen(DONE, "w");
    if (d) fclose(d);
}

/* A menü kérésére billentyűt nyomunk (soronként egy billentyűkód). */
static void serve(int fd) {
    int pipe = open(KEYS, O_RDWR);
    if (pipe < 0) { say("cannot open the key pipe"); return; }
    char buf[64];
    int used = 0;
    for (;;) {
        ssize_t n = read(pipe, buf + used, sizeof buf - 1 - used);
        if (n <= 0) { sleep_ms(50); continue; }
        used += n;
        buf[used] = 0;
        char *line = buf, *end;
        while ((end = strchr(line, '\n'))) {
            *end = 0;
            int code = atoi(line);
            if (code == KEY_F9 || code == KEY_F12) press(fd, code);
            line = end + 1;
        }
        used = strlen(line);
        memmove(buf, line, used + 1);
        if (used >= (int)sizeof buf - 2) used = 0;
    }
}

static void emit(int fd, int type, int code, int value) {
    struct event32 ev;
    memset(&ev, 0, sizeof ev);
    ev.type = type;
    ev.code = code;
    ev.value = value;
    if (write(fd, &ev, sizeof ev) < 0) { /* nincs teendő */ }
}

_Static_assert(sizeof(struct event32) == 16, "event size");

int main(void) {
    double start = now();
    int fd = open("/dev/uinput", O_WRONLY | O_NONBLOCK);
    if (fd < 0) { say("no /dev/uinput"); return 1; }
    ioctl(fd, UI_SET_EVBIT, EV_KEY);
    ioctl(fd, UI_SET_KEYBIT, KEY_F9);
    ioctl(fd, UI_SET_KEYBIT, KEY_F12);
    unlink(KEYS);
    mkfifo(KEYS, 0600);
    struct uinput_user_dev dev;
    memset(&dev, 0, sizeof dev);
    strncpy(dev.name, NAME, UINPUT_MAX_NAME_SIZE - 1);
    dev.id.bustype = BUS_USB;
    dev.id.vendor = 1;
    dev.id.product = 2;
    dev.id.version = 1;
    if (write(fd, &dev, sizeof dev) != sizeof dev || ioctl(fd, UI_DEV_CREATE) < 0) {
        say("cannot create the virtual keyboard");
        return 1;
    }

    /* A menümag elindulása, és hogy a MiSTer megnyitotta az eszközünket. */
    int menu = 0;
    char node[128] = "";
    while (now() - start < 20) {
        char core[64];
        if (!menu && read_line("/tmp/CORENAME", core, sizeof core) && !strcasecmp(core, "MENU")) menu = 1;
        if (!node[0]) {
            DIR *dir = opendir("/sys/class/input");
            struct dirent *e;
            while (dir && (e = readdir(dir))) {
                char name[128];
                if (strncmp(e->d_name, "event", 5)) continue;
                device_name(e->d_name, name, sizeof name);
                if (!strcmp(name, NAME)) snprintf(node, sizeof node, "/dev/input/%s", e->d_name);
            }
            if (dir) closedir(dir);
        }
        if (menu && node[0] && opened_by_mister(node)) break;
        sleep_ms(10);
    }
    if (!menu || !node[0]) { say("the menu core did not start"); finish(NULL); serve(fd); return 0; }

    /* Megvárjuk, hogy a gyári menü lefoglalja a kontrollert: csak ebből látszik
     * biztosan, hogy az F9 után tényleg átváltott. */
    double waited = now();
    while (released() != 0 && now() - waited < 3) sleep_ms(10);
    if (released() != 0) {
        say("cannot check the switch (no grabbed controller); leaving it to the menu");
        finish(NULL);
        serve(fd);
        return 0;
    }
    for (int attempt = 1; attempt <= 12; attempt++) {
        press(fd, KEY_F9);
        for (int i = 0; i < 15; i++) {  /* 0,3 mp */
            sleep_ms(20);
            if (released() == 1) {
                blank();
                finish("switched");
                char msg[64];
                snprintf(msg, sizeof msg, "switched (attempt %d)", attempt);
                say(msg);
                serve(fd);
                return 0;
            }
        }
    }
    say("the stock menu did not let go");
    finish(NULL);
    serve(fd);
    return 0;
}
