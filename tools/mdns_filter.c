/* LD_PRELOAD shim for the Network screenshot: drops every received UDP datagram whose
 * source is not this machine, so only the fake hosts from demo_mdns.py (which answer from
 * this machine) reach the app and no real LAN host names leak into the image.
 *
 *   gcc -shared -fPIC -O2 -o /tmp/mdns_filter.so tools/mdns_filter.c -ldl
 */
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <dlfcn.h>
#include <ifaddrs.h>
#include <netinet/in.h>
#include <string.h>
#include <sys/socket.h>

static int is_local(const struct sockaddr *sa) {
    if (sa->sa_family == AF_INET6) return 0;
    if (sa->sa_family != AF_INET) return 1; /* not a datagram source (e.g. TCP) */
    uint32_t a = ((const struct sockaddr_in *)sa)->sin_addr.s_addr;
    if ((ntohl(a) >> 24) == 127) return 1;
    struct ifaddrs *list, *i;
    int ok = 0;
    if (getifaddrs(&list)) return 1;
    for (i = list; i && !ok; i = i->ifa_next)
        if (i->ifa_addr && i->ifa_addr->sa_family == AF_INET &&
            ((struct sockaddr_in *)i->ifa_addr)->sin_addr.s_addr == a)
            ok = 1;
    freeifaddrs(list);
    return ok;
}

ssize_t recvfrom(int fd, void *buf, size_t len, int flags, struct sockaddr *src, socklen_t *alen) {
    static ssize_t (*real)(int, void *, size_t, int, struct sockaddr *, socklen_t *);
    if (!real) real = dlsym(RTLD_NEXT, "recvfrom");
    for (;;) {
        struct sockaddr_storage ss;
        socklen_t sl = sizeof ss;
        ssize_t n = real(fd, buf, len, flags, (struct sockaddr *)&ss, &sl);
        if (n < 0 || sl == 0 || is_local((struct sockaddr *)&ss)) {
            if (src && alen && n >= 0) {
                socklen_t c = sl < *alen ? sl : *alen;
                memcpy(src, &ss, c);
                *alen = sl;
            }
            return n;
        }
        if (flags & MSG_PEEK) return -1;
    }
}

ssize_t recvmsg(int fd, struct msghdr *m, int flags) {
    static ssize_t (*real)(int, struct msghdr *, int);
    if (!real) real = dlsym(RTLD_NEXT, "recvmsg");
    for (;;) {
        ssize_t n = real(fd, m, flags);
        if (n < 0 || !m->msg_name || m->msg_namelen == 0 ||
            is_local((struct sockaddr *)m->msg_name))
            return n;
        if (flags & MSG_PEEK) return -1;
    }
}
