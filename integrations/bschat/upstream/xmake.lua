-- Muonium integration changes: 2026-11-25; see ../UPSTREAM.md.
add_rules("mode.debug", "mode.release")

add_repositories("levimc-repo https://github.com/LiteLDev/xmake-repo.git")

option("target_type")
    set_default("server")
    set_showmenu(true)
    set_values("server", "client")
option_end()

-- LeviLamina SDK，按 target_type 拉取服务端或客户端构建（开发基线 26.60.7）
option("ll_sdk_root")
    set_default("")
    set_description("Exact official 26.60.7 binary SDK (no loader rebuild)")
option_end()
local sdk_root = get_config("ll_sdk_root")
local sdk_packages = {"entt", "expected-lite", "fmt", "gsl", "glm", "leveldb", "magic_enum", "nlohmann_json", "rapidjson", "type_safe", "pcg_cpp", "pfr", "symbolprovider", "parallel-hashmap", "concurrentqueue", "stb", "bedrockdata"}
if sdk_root and #sdk_root > 0 then
    add_requires("entt v4.0.0", "expected-lite v0.8.0", "fmt 11.2.0", "gsl v4.2.0", "glm 1.0.1", "leveldb 1.23", "magic_enum v0.9.7", "nlohmann_json v3.12.0", "rapidjson 2025.02.05", "type_safe v0.2.4", "pcg_cpp v1.0.0", "pfr 2.1.1", "symbolprovider v1.3.0", "parallel-hashmap v2.0.0", "concurrentqueue v1.0.4", "stb 2025.03.14")
    add_requires(is_config("target_type", "client") and "bedrockdata v26.60.5-client.14" or "bedrockdata v26.60.6-server.14")
else
    add_requires("levilamina 26.60.7", {configs = {target_type = get_config("target_type")}})
end
add_requires("levibuildscript")

-- 26.10.14 曾把 rapidjson 钉在 v1.1.0，而该版本的 GenericStringRef::operator= 会给 const 成员赋值，
-- clang 20+ 直接判为错误，且 MC 头文件链（mc/_HeaderOutputPredefine.h）必然引入 rapidjson，
-- 于是任何包含 MC 头的 TU 都编不过（MemoryOperators.cpp 首当其冲），当时靠
-- add_requireconfs 覆盖成 2025.02.05 绕过。26.40.6 起 SDK 自己就 add_requires("rapidjson 2025.02.05")，
-- 覆盖已无必要，删掉即可（删掉后仍编过，编译单元里的 rapidjson 头路径未变）。

-- 核心引擎依赖：Opus 编解码（静态链接）、nlohmann-json（header-only，配置序列化）
add_requires("libopus v1.5.2", {configs = {shared = false}})
add_requires("nlohmann_json")

if not has_config("vs_runtime") then
    set_runtimes("MD")
end

-- 与 LeviLamina 模板一致的 Windows/Clang 编译标志
function apply_common_windows_flags()
    if is_plat("windows") then
        local vc_tools = os.getenv("VCToolsInstallDir")
        if vc_tools then
            add_linkdirs(path.join(vc_tools, "atlmfc", "lib", "x64"))
        end
        add_defines("NOMINMAX", "UNICODE", "_UNICODE")
        -- clang 20.1.8 /EHa mis-emits MSVC std::variant destructors (minimal
        -- fixture retained in the verification report). Standard C++ unwinding
        -- is sufficient here; no integration code catches SEH exceptions.
        set_exceptions("none")
        add_cxflags("/EHsc", "/utf-8", "/W4", "/w44265", "/w44289", "/w44296", "/w45263", "/w44738", "/w45204")
        add_cxflags(
            "-Wno-microsoft-cast",
            "-Wno-invalid-offsetof",
            "-Wno-c++2b-extensions",
            "-Wno-microsoft-include",
            "-Wno-overloaded-virtual",
            "-Wno-ignored-qualifiers",
            "-Wno-missing-field-initializers",
            "-Wno-potentially-evaluated-expression",
            "-Wno-pragma-system-header-outside-header",
            {tools = {"clang_cl"}}
        )
        set_toolchains("clang-cl")
    end
end

-- 核心引擎：纯 C++ 静态库，零 LeviLamina 依赖，可独立单测
target("bschat-core")
    set_kind("static")
    set_languages("c++20")
    apply_common_windows_flags()
    add_packages("libopus", "nlohmann_json")
    add_includedirs("src", {public = true}) -- 头文件统一以 core/... 引用
    add_files("src/core/**.cpp")
    add_headerfiles("src/core/**.h")

-- 模组本体：按 target_type 编译服务端或客户端适配层
target("bschat")
    set_kind("shared")
    set_languages("c++20")
    apply_common_windows_flags()
    add_deps("bschat-core")
    add_rules("@levibuildscript/linkrule")
    add_rules("@levibuildscript/modpacker", {modVersion="0.1.4-muonium.1"})
    if sdk_root and #sdk_root > 0 then
        add_includedirs(path.join(sdk_root, "include"))
        add_linkdirs(path.join(sdk_root, "lib"))
        add_links("LeviLamina")
        add_defines(is_config("target_type", "client") and "LL_PLAT_C" or "LL_PLAT_S",
                    "ENTT_PACKED_PAGE=128", "ENTT_SPARSE_PAGE=4096", "ENTT_NO_MIXIN", "_HAS_CXX23=1")
        add_packages(table.unpack(sdk_packages))
    else
        add_packages("levilamina")
    end
    add_includedirs("src", "src/core", "../bridge", {public = true})
    add_files("src/shared/**.cpp")
    add_headerfiles("src/shared/**.h")
    if is_plat("windows") then
        add_files("src/shared/MemoryOperators.cpp")
    end
    if is_config("target_type", "server") then
        add_includedirs("src/server", "third_party/sherpa-onnx")
        add_files("src/server/**.cpp")
    else
        add_includedirs("src/client")
        add_files("src/client/**.cpp")
        add_headerfiles("src/client/**.h")
        add_packages("stb")
        if is_plat("windows") then
            add_syslinks("ole32", "uuid")
            -- LeviLamina's client event emitters self-register through static
            -- initializers in the SDK archive. Keep those archive members in
            -- the native mod; otherwise EventBus has no emitter and every
            -- client listener registration returns false.
            add_links("LeviLamina", {wholearchive = true})
        end
    end
    -- modpacker 只搬运 dll/pdb/manifest.json，语言文件、面板定义与图标需要自己拷贝，
    -- 否则 ll::i18n / 面板加载 / HUD 图标在运行时拿不到内容（文案回落键名、面板不可用、图标缺失）。
    after_build(function (target)
        local function copy_json_dir(source, destination)
            if not os.isdir(source) then
                return
            end
            os.mkdir(destination)
            for _, file in ipairs(os.files(path.join(source, "*.json"))) do
                os.cp(file, path.join(destination, path.filename(file)))
            end
        end
        -- 图标目录是普通 PNG 资源（不是资源包），整个目录树都要拷。
        local function copy_tree(source, destination)
            if not os.isdir(source) then
                return
            end
            for _, file in ipairs(os.files(path.join(source, "**"))) do
                local target = path.join(destination, path.relative(file, source))
                os.mkdir(path.directory(target))
                os.cp(file, target)
            end
        end
        local modDir = path.join(os.projectdir(), "bin", target:name())
        copy_json_dir(path.join(os.projectdir(), "lang"), path.join(modDir, "lang"))
        if is_config("target_type", "server") then
            copy_json_dir(path.join(os.projectdir(), "panels"), path.join(modDir, "panels"))
            -- STT 模型下载器：部署目录只分发这一个文件，用户自行选型下载模型。
            -- 其余 scripts/*.ps1 是构建/冒烟测试用的开发工具，不进发布包。
            os.cp(
                path.join(os.projectdir(), "scripts", "Install-SttModel.cmd"),
                path.join(modDir, "Install-SttModel.cmd")
            )
        else
            copy_json_dir(path.join(os.projectdir(), "panels"), path.join(modDir, "panels"))
            copy_tree(path.join(os.projectdir(), "icons"), path.join(modDir, "icons"))
        end
    end)

-- 单元测试：host 运行，链接 core 静态库与第三方依赖，不进入默认构建。
-- 额外编译 server/session、server/mixer、server/stt（零 LeviLamina 依赖的纯逻辑层），
-- 覆盖会话切分/限速、混音 tick/待发队列、STT worker 管线单测。
target("bschat-tests")
    set_default(false)
    set_kind("binary")
    set_languages("c++20")
    apply_common_windows_flags()
    add_deps("bschat-core")
    add_packages("libopus", "nlohmann_json")
    add_includedirs("src", "tests", "third_party/sherpa-onnx")
    add_files(
        "tests/**.cpp",
        "src/shared/ui/PanelDefinition.cpp",
        "src/shared/ui/PanelRegistry.cpp",
        "src/shared/ui/FormPlan.cpp",
        "src/server/session/*.cpp",
        "src/server/mixer/*.cpp",
        "src/server/stt/*.cpp",
        "src/server/entry/ServerRuntime.cpp",
        "src/server/admin/*.cpp",
        "src/client/audio/AgcProcessor.cpp",
        "src/client/audio/WasapiAudio.cpp",
        "src/client/hud/SubtitleOverlay.cpp",
        "src/client/hud/StatusOverlay.cpp",
        "src/client/ui/ConfigBinding.cpp",
        "src/client/entry/ClientRuntime.cpp",
        "src/client/input/Triggers.cpp",
        "src/client/input/KeyNames.cpp",
        "tests/client/**.cpp"
    )
    add_syslinks("ole32", "uuid")
