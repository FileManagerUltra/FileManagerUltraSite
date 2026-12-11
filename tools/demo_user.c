/* LD_PRELOAD shim for screenshots: the capturing user's account shows as "demo".
 *
 * The app reads /etc/passwd and /etc/group itself (for the owner and group names in the
 * Details view and the owner pickers in Properties), so opening either is redirected to a
 * small demo copy: root, a few system accounts and "demo" with your own uid and gid. The
 * libc lookups (getpwuid, getgrgid) are patched too. No real account name or other user
 * on this machine can then appear in an image.
 *
 *   gcc -shared -fPIC -O2 -o /tmp/demo_user.so tools/demo_user.c -ldl
 *   (capture.py writes the demo files and sets LD_PRELOAD for the app when this exists)
 */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <fcntl.h>
#include <grp.h>
#include <pwd.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static char demo[] = "demo";

static const char *redirect(const char *path) {
    if (!path) return path;
    if (strcmp(path, "/etc/passwd") == 0) {
        const char *p = getenv("DEMO_PASSWD");
        return p ? p : path;
    }
    if (strcmp(path, "/etc/group") == 0) {
        const char *p = getenv("DEMO_GROUP");
        return p ? p : path;
    }
    return path;
}

#define OPEN_LIKE(name)                                                         \
    int name(const char *path, int flags, ...) {                                \
        static int (*real)(const char *, int, ...);                             \
        if (!real) real = dlsym(RTLD_NEXT, #name);                              \
        va_list ap; va_start(ap, flags); int mode = va_arg(ap, int); va_end(ap); \
        return real(redirect(path), flags, mode);                               \
    }
OPEN_LIKE(open)
OPEN_LIKE(open64)

#define OPENAT_LIKE(name)                                                       \
    int name(int dir, const char *path, int flags, ...) {                       \
        static int (*real)(int, const char *, int, ...);                        \
        if (!real) real = dlsym(RTLD_NEXT, #name);                              \
        va_list ap; va_start(ap, flags); int mode = va_arg(ap, int); va_end(ap); \
        return real(dir, redirect(path), flags, mode);                          \
    }
OPENAT_LIKE(openat)
OPENAT_LIKE(openat64)

FILE *fopen(const char *path, const char *mode) {
    static FILE *(*real)(const char *, const char *);
    if (!real) real = dlsym(RTLD_NEXT, "fopen");
    return real(redirect(path), mode);
}

FILE *fopen64(const char *path, const char *mode) {
    static FILE *(*real)(const char *, const char *);
    if (!real) real = dlsym(RTLD_NEXT, "fopen64");
    return real(redirect(path), mode);
}

static void fix_pw(struct passwd *p) {
    if (p && p->pw_uid == getuid()) { p->pw_name = demo; p->pw_gecos = demo; }
}

static void fix_gr(struct group *g) {
    if (g && g->gr_gid == getgid()) g->gr_name = demo;
}

struct passwd *getpwuid(uid_t uid) {
    static struct passwd *(*real)(uid_t);
    if (!real) real = dlsym(RTLD_NEXT, "getpwuid");
    struct passwd *p = real(uid);
    fix_pw(p);
    return p;
}

int getpwuid_r(uid_t uid, struct passwd *pw, char *buf, size_t len, struct passwd **res) {
    static int (*real)(uid_t, struct passwd *, char *, size_t, struct passwd **);
    if (!real) real = dlsym(RTLD_NEXT, "getpwuid_r");
    int rc = real(uid, pw, buf, len, res);
    if (rc == 0 && res) fix_pw(*res);
    return rc;
}

struct group *getgrgid(gid_t gid) {
    static struct group *(*real)(gid_t);
    if (!real) real = dlsym(RTLD_NEXT, "getgrgid");
    struct group *g = real(gid);
    fix_gr(g);
    return g;
}

int getgrgid_r(gid_t gid, struct group *gr, char *buf, size_t len, struct group **res) {
    static int (*real)(gid_t, struct group *, char *, size_t, struct group **);
    if (!real) real = dlsym(RTLD_NEXT, "getgrgid_r");
    int rc = real(gid, gr, buf, len, res);
    if (rc == 0 && res) fix_gr(*res);
    return rc;
}
