// Offline macOS load/transfer experiment only. Built against the running
// engine's own C ABI. No Godot objects are retained across calls.
#include "gdextension_interface.h"
#include "worker.hpp"

namespace {
GDExtensionInterfaceGetProcAddress get_proc;
GDExtensionClassLibraryPtr library;

template <typename T> T api(const char *name) {
    return reinterpret_cast<T>(get_proc(name));
}

constexpr auto str_type = GDEXTENSION_VARIANT_TYPE_STRING;
constexpr auto name_type = GDEXTENSION_VARIANT_TYPE_STRING_NAME;

// Runner validates these sizes against extension_api.json before compiling.
template <GDExtensionVariantType Type> struct Local {
    alignas(void *) unsigned char data[sizeof(void *)];
    Local() = default;
    Local(const Local &) = delete;
    Local &operator=(const Local &) = delete;
    ~Local() {
        api<GDExtensionInterfaceVariantGetPtrDestructor>("variant_get_ptr_destructor")(Type)(data);
    }
};

struct Name : Local<name_type> {
    explicit Name(const char *s) {
        api<GDExtensionInterfaceStringNameNewWithLatin1Chars>("string_name_new_with_latin1_chars")(data, s, false);
    }
};

void transfer(GDExtensionConstStringPtr source, GDExtensionUninitializedStringPtr dest) {
    auto encode = api<GDExtensionInterfaceStringToUtf8Chars>("string_to_utf8_chars");
    const auto n = encode(source, nullptr, 0);
    std::string bytes(n, '\0');
    encode(source, bytes.data(), n);
    bytes = dupre::worker::command(bytes);
    api<GDExtensionInterfaceStringNewWithUtf8CharsAndLen2>("string_new_with_utf8_chars_and_len2")(
        dest, bytes.data(), bytes.size());
}

void call(void *, GDExtensionClassInstancePtr, const GDExtensionConstVariantPtr *args,
          GDExtensionInt count, GDExtensionVariantPtr out, GDExtensionCallError *error) {
    if (count != 1) {
        error->error = count < 1 ? GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS : GDEXTENSION_CALL_ERROR_TOO_MANY_ARGUMENTS;
        error->expected = 1;
        return;
    }
    if (api<GDExtensionInterfaceVariantGetType>("variant_get_type")(args[0]) != str_type) {
        error->error = GDEXTENSION_CALL_ERROR_INVALID_ARGUMENT;
        error->argument = 0;
        error->expected = str_type;
        return;
    }
    Local<str_type> input, result;
    api<GDExtensionInterfaceGetVariantToTypeConstructor>("get_variant_to_type_constructor")(str_type)(
        input.data, const_cast<void *>(args[0]));
    transfer(input.data, result.data);
    api<GDExtensionInterfaceVariantDestroy>("variant_destroy")(out);
    api<GDExtensionInterfaceGetVariantFromTypeConstructor>("get_variant_from_type_constructor")(str_type)(
        out, result.data);
    error->error = GDEXTENSION_CALL_OK;
}

void ptrcall(void *, GDExtensionClassInstancePtr, const GDExtensionConstTypePtr *args, GDExtensionTypePtr out) {
    api<GDExtensionInterfaceVariantGetPtrDestructor>("variant_get_ptr_destructor")(str_type)(out);
    transfer(args[0], out);
}

void initialize(void *, GDExtensionInitializationLevel level) {
    if (level != GDEXTENSION_INITIALIZATION_SCENE) return;
    Name probe("DupreWorkerProbe"), parent("RefCounted"), empty(""), method("command"), param("payload");
    GDExtensionClassCreationInfo5 info{};
    info.is_abstract = true;
    info.is_exposed = true;
    api<GDExtensionInterfaceClassdbRegisterExtensionClass5>("classdb_register_extension_class5")(
        library, probe.data, parent.data, &info);

    Local<str_type> hint;
    api<GDExtensionInterfaceStringNewWithUtf8Chars>("string_new_with_utf8_chars")(hint.data, "");
    GDExtensionPropertyInfo arg{str_type, param.data, empty.data, 0, hint.data, 6};
    GDExtensionPropertyInfo ret{str_type, empty.data, empty.data, 0, hint.data, 6};
    GDExtensionClassMethodArgumentMetadata metadata = GDEXTENSION_METHOD_ARGUMENT_METADATA_NONE;
    GDExtensionClassMethodInfo fn{};
    fn.name = method.data;
    fn.call_func = call;
    fn.ptrcall_func = ptrcall;
    fn.method_flags = GDEXTENSION_METHOD_FLAG_NORMAL | GDEXTENSION_METHOD_FLAG_STATIC;
    fn.has_return_value = true;
    fn.return_value_info = &ret;
    fn.argument_count = 1;
    fn.arguments_info = &arg;
    fn.arguments_metadata = &metadata;
    api<GDExtensionInterfaceClassdbRegisterExtensionClassMethod>("classdb_register_extension_class_method")(
        library, probe.data, &fn);
}

void deinitialize(void *, GDExtensionInitializationLevel level) {
    if (level != GDEXTENSION_INITIALIZATION_SCENE) return;
    dupre::worker::shutdown();
    Name probe("DupreWorkerProbe");
    api<GDExtensionInterfaceClassdbUnregisterExtensionClass>("classdb_unregister_extension_class")(library, probe.data);
}
} // namespace

extern "C" GDExtensionBool dupre_init(GDExtensionInterfaceGetProcAddress api_lookup,
                                      GDExtensionClassLibraryPtr lib, GDExtensionInitialization *init) {
    get_proc = api_lookup;
    library = lib;
    init->minimum_initialization_level = GDEXTENSION_INITIALIZATION_SCENE;
    init->userdata = nullptr;
    init->initialize = initialize;
    init->deinitialize = deinitialize;
    return true;
}
