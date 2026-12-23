/* SPDX-License-Identifier: AGPL-3.0-only
 * Deep Live Cam Studio, 2026-12-23.
 *
 * Project-owned CPython bridge to the documented Windows SDK interlocked
 * intrinsic. This does not contain or link pyvirtualcam or OBS code.
 */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <windows.h>
#include <intrin.h>
#include <stdint.h>
#include <string.h>

#pragma intrinsic(_InterlockedExchange)
typedef char dlc_windows_long_is_u32[(sizeof(long) == 4) ? 1 : -1];

/*
 * Use a writable buffer, not an arbitrary address passed by a Python caller.
 * Its naturally aligned 32-bit contents are exchanged atomically with a full
 * memory barrier (including when backed by a mapped view in another process).
 */
static PyObject *
exchange_u32(PyObject *self, PyObject *args)
{
    PyObject *target;
    PyObject *value_obj;
    Py_buffer view;
    unsigned long value;
    long signed_value;
    long previous;
    (void)self;

    if (!PyArg_UnpackTuple(args, "exchange_u32", 2, 2, &target, &value_obj))
        return NULL;
    value = PyLong_AsUnsignedLong(value_obj);
    if (PyErr_Occurred())
        return NULL;

    if (PyObject_GetBuffer(target, &view, PyBUF_WRITABLE) < 0)
        return NULL;
    if (view.len != (Py_ssize_t)sizeof(long) || view.buf == NULL ||
        (uintptr_t)view.buf % sizeof(long) != 0) {
        PyBuffer_Release(&view);
        PyErr_SetString(PyExc_ValueError,
                        "Atomic exchange requires an aligned writable four-byte buffer");
        return NULL;
    }

    /* Preserve every uint32 bit pattern, including the high bit. */
    memcpy(&signed_value, &value, sizeof(signed_value));
    previous = _InterlockedExchange((volatile long *)view.buf, signed_value);
    PyBuffer_Release(&view);
    return PyLong_FromUnsignedLong((unsigned long)previous);
}

static PyMethodDef methods[] = {
    {"exchange_u32", exchange_u32, METH_VARARGS,
     "Atomically exchange an aligned writable uint32 buffer; return old value."},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT,
    "_obs_atomic",
    "Windows SDK atomic publication bridge for the OBS frame queue.",
    -1,
    methods
};

PyMODINIT_FUNC
PyInit__obs_atomic(void)
{
    return PyModule_Create(&module);
}
