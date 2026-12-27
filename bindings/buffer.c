// Optional CPython transport for packed full frames. Only Blood reads pixels.
#define PY_SSIZE_T_CLEAN
#define Py_LIMITED_API 0x030b0000
#include <Python.h>
#include <stdint.h>
#include <string.h>
#include "framegate.h"

#ifdef _WIN32
// Compare the real imported address with ctypes, not a linker thunk.
extern __typeof__(fg_compare) *__imp_fg_compare;
#define ENTRY __imp_fg_compare
#else
#define ENTRY fg_compare
#endif

#ifdef FG_V3
#define NAME "_buffer_v3"
#define INIT PyInit__buffer_v3
#else
#define NAME "_buffer_baseline"
#define INIT PyInit__buffer_baseline
#endif

// Buffer exports can normalize singleton strides. Leave those to Python,
// which checks the ndarray's original strides. Guard products before use.
static int packed(const Py_buffer *v) {
    if (!v->buf || v->suboffsets || !v->format || strcmp(v->format, "B") ||
        v->itemsize != 1 || (v->ndim != 2 && v->ndim != 3) ||
        !v->shape || !v->strides) return 0;
    Py_ssize_t h = v->shape[0], w = v->shape[1];
    Py_ssize_t c = v->ndim == 2 ? 1 : v->shape[2];
    if (v->ndim == 3 && ((c != 3 && c != 4) || v->strides[2] != 1)) return 0;
    return h > 1 && h <= INT32_MAX && w > 1 && w <= INT32_MAX / c &&
           v->strides[1] == c && v->strides[0] == w * c && v->len == h * (w * c);
}

static int overlaps(const Py_buffer *input, const Py_buffer *out) {
    uintptr_t a = (uintptr_t)input->buf, b = (uintptr_t)out->buf;
    return a <= b ? b - a < (uintptr_t)input->len : a - b < (uintptr_t)out->len;
}

static int writable_record(const Py_buffer *v) {
    return v->buf && !v->suboffsets && !v->readonly && v->ndim == 1 &&
           v->strides && v->strides[0] == 8 && v->itemsize == 8 &&
           v->len >= 5 * 8 && (uintptr_t)v->buf % 8 == 0 && v->format &&
           (!strcmp(v->format, "Q") || !strcmp(v->format, "L"));
}

// Return None for the general adapter to handle unsupported layouts and
// validation errors. A failed Blood call must never be retried silently.
static PyObject *compare(PyObject *self, PyObject *args) {
    PyObject *a, *b, *out, *result = NULL;
    int threshold, scalar, status;
    Py_buffer av = {0}, bv = {0}, dst = {0};
    const int request = PyBUF_STRIDES | PyBUF_FORMAT;
    uint64_t local[5];
    uint64_t *record = local;

    if (!PyArg_ParseTuple(args, "OOOii", &a, &b, &out, &threshold, &scalar)) return NULL;
    if ((unsigned)threshold > 255 || (unsigned)scalar > 1) Py_RETURN_NONE;
    if (PyObject_GetBuffer(a, &av, request) < 0) return NULL;
    if (PyObject_GetBuffer(b, &bv, request) < 0) goto cleanup;
    if (!packed(&av) || !packed(&bv) || av.ndim != bv.ndim ||
        av.shape[0] != bv.shape[0] || av.shape[1] != bv.shape[1] ||
        av.strides[1] != bv.strides[1]) goto fallback;
    if (out != Py_None) {
        if (PyObject_GetBuffer(out, &dst, request) < 0) goto cleanup;
        if (!writable_record(&dst) || overlaps(&av, &dst) || overlaps(&bv, &dst)) goto fallback;
        record = dst.buf;
    }

    uint64_t w = av.shape[1], h = av.shape[0];
    uint64_t cfg[13] = {w, h, av.strides[1], av.strides[0], bv.strides[0],
                        0, 0, w, h, threshold, 0, 0, scalar};
    Py_BEGIN_ALLOW_THREADS
    status = fg_compare(av.buf, av.len, bv.buf, bv.len, cfg, 13, record, 5);
    Py_END_ALLOW_THREADS
    if (status != 1) {
        PyErr_Format(PyExc_RuntimeError, "Blood rejected comparison (status %d)", status);
        goto cleanup;
    }
    result = Py_BuildValue("(K(KKKK)O)", (unsigned long long)record[0],
        (unsigned long long)record[1], (unsigned long long)record[2],
        (unsigned long long)record[3], (unsigned long long)record[4], Py_None);
    goto cleanup;

fallback:
    result = Py_NewRef(Py_None);
cleanup:
    if (dst.obj) PyBuffer_Release(&dst);
    if (bv.obj) PyBuffer_Release(&bv);
    PyBuffer_Release(&av);
    return result;
}

static PyObject *address(PyObject *self, PyObject *args) {
    return PyLong_FromVoidPtr((void *)ENTRY);
}

static PyMethodDef methods[] = {
    {"compare", compare, METH_VARARGS, NULL},
    {"address", address, METH_NOARGS, NULL},
    {NULL, NULL, 0, NULL}
};
static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT, NAME, NULL, -1, methods
};
PyMODINIT_FUNC INIT(void) { return PyModule_Create(&module); }
