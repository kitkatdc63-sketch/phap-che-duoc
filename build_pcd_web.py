#!/usr/bin/env python3
"""Reproducible generator for EduQuiz - Pháp Chế Dược (single-file HTML).

Clones the canonical `duoc-lam-sang/index.html` template and swaps only
subject-specific data, storage keys, IndexedDB name, scoped sync key
(`pcd:<uuid>`), gamification ranks, Law Reference Tool (`W`), and
Law Handbook (`H`) using `pcd_data_payload.json` and `pcd_domain_content.json`.
"""

from __future__ import annotations

import json
import re
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent
WORKSPACE_DIR = ROOT_DIR.parent
TEMPLATE_PATH = WORKSPACE_DIR / "duoc-lam-sang" / "index.html"
PAYLOAD_PATH = ROOT_DIR / "pcd_data_payload.json"
DOMAIN_PATH = ROOT_DIR / "pcd_domain_content.json"
OUTPUT_PATH = ROOT_DIR / "index.html"


def replace_once(text: str, target: str, replacement: str, label: str) -> str:
    count = text.count(target)
    if count != 1:
        raise RuntimeError(f"[{label}] Expected exactly 1 match, found {count}.")
    return text.replace(target, replacement, 1)


def replace_all_exact(text: str, target: str, replacement: str, min_count: int, label: str) -> str:
    count = text.count(target)
    if count < min_count:
        raise RuntimeError(f"[{label}] Expected >= {min_count} matches, found {count}.")
    return text.replace(target, replacement)


def replace_block(text: str, start_marker: str, end_marker: str, replacement: str, label: str) -> str:
    start_idx = text.find(start_marker)
    if start_idx == -1:
        raise RuntimeError(f"[{label}] Start marker not found: {start_marker!r}")
    end_idx = text.find(end_marker, start_idx)
    if end_idx == -1:
        raise RuntimeError(f"[{label}] End marker not found: {end_marker!r}")
    return text[:start_idx] + replacement + text[end_idx:]


def js_json(obj: object, indent: int | None = None) -> str:
    if indent is None:
        return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return json.dumps(obj, ensure_ascii=False, indent=indent)


def build_ranks_js(ranks: list[dict]) -> str:
    lines = ["    // --- 6. GAMIFICATION RANKS ---", "    const RANKS = ["]
    for i, r in enumerate(ranks):
        max_exp = "Infinity" if r.get("maxExp") is None else str(r["maxExp"])
        comma = "," if i < len(ranks) - 1 else ""
        lines.append(
            "      { "
            f"level: {r['level']}, "
            f"name: {js_json(r['name'])}, "
            f"shortName: {js_json(r['shortName'])}, "
            f"icon: {js_json(r['icon'])}, "
            f"minExp: {r['minExp']}, "
            f"maxExp: {max_exp}"
            " }" + comma
        )
    lines.append("    ];\n\n")
    return "\n".join(lines)


def build_law_reference_modal_js() -> str:
    return """    // --- 7. PHÁP CHẾ DƯỢC LAW REFERENCE & RETAIL MARKUP CALCULATOR MODAL ---
    const LawReferenceModal = ({ isOpen, onClose, onFilterQuestions, rawQuestions }) => {
      const [activeSection, setActiveSection] = useState('law'); // 'law' | 'markup'
      const [activeDocId, setActiveDocId] = useState(LAW_REFERENCE_GROUPS[0]?.id || 'luat_duoc_2016');
      const [lawSearch, setLawSearch] = useState('');
      const [chapterFilter, setChapterFilter] = useState('all');

      // Interactive Retail Drug Markup Calculator (Điều 136 NĐ 54/2017/NĐ-CP)
      const [purchasePrice, setPurchasePrice] = useState('4500');
      const [unitQty, setUnitQty] = useState('1');
      const [priceExcludesVat, setPriceExcludesVat] = useState(false);

      const filteredDocs = useMemo(() => {
        const q = lawSearch.trim().toLowerCase();
        return LAW_REFERENCE_GROUPS.filter(g => {
          if (chapterFilter !== 'all' && g.chapterId !== Number(chapterFilter)) return false;
          if (!q) return true;
          const haystack = [
            g.docCode || '',
            g.name || '',
            g.badge || '',
            ...(g.keywords || []),
            ...(g.items || []).map(it => `${it.label} ${it.value} ${it.note}`)
          ].join(' ').toLowerCase();
          return haystack.includes(q);
        });
      }, [lawSearch, chapterFilter]);

      const activeDoc = useMemo(() => {
        return filteredDocs.find(g => g.id === activeDocId) || filteredDocs[0] || LAW_REFERENCE_GROUPS[0];
      }, [filteredDocs, activeDocId]);

      const relatedCount = useMemo(() => {
        if (!activeDoc) return 0;
        const kwMatched = rawQuestions.filter(q => {
          const text = getQuestionSearchText(q);
          return (activeDoc.keywords || []).some(kw => text.includes(kw));
        });
        if (kwMatched.length > 0) return kwMatched.length;
        return activeDoc.chapterId ? rawQuestions.filter(q => q.chapter === activeDoc.chapterId).length : 0;
      }, [activeDoc, rawQuestions]);

      const markupCalc = useMemo(() => {
        const rawP = parseFloat(String(purchasePrice).replace(/,/g, '.'));
        const qty = Math.max(1, parseInt(unitQty, 10) || 1);
        if (!Number.isFinite(rawP) || rawP <= 0) return null;
        const effectivePrice = priceExcludesVat ? rawP * 1.05 : rawP;
        const tiers = RETAIL_MARKUP_RULES.tiers || [];
        const matchedTier = tiers.find(t =>
          effectivePrice > t.minExclusive && (t.maxInclusive === null || effectivePrice <= t.maxInclusive)
        ) || tiers[0];
        const markupRate = matchedTier.maxMarkupPercent / 100;
        const maxMarkupPerUnit = effectivePrice * markupRate;
        const maxRetailPerUnit = effectivePrice + maxMarkupPerUnit;
        return {
          rawPrice: rawP,
          effectivePrice,
          qty,
          tier: matchedTier,
          maxMarkupPerUnit,
          maxRetailPerUnit,
          totalMarkup: maxMarkupPerUnit * qty,
          totalRetail: maxRetailPerUnit * qty
        };
      }, [purchasePrice, unitQty, priceExcludesVat]);

      const formatVnd = (num) => {
        if (!Number.isFinite(num)) return '0';
        const rounded = Math.round(num * 100) / 100;
        return new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 2 }).format(rounded);
      };

      if (!isOpen) return null;

      return (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-5 bg-black/60 backdrop-blur-md">
          <div className="apple-card rounded-[28px] p-5 sm:p-7 max-w-4xl w-full max-h-[92vh] overflow-y-auto relative shadow-2xl">
            <div className="flex items-center justify-between pb-4 border-b border-black/[0.06] dark:border-white/[0.08]">
              <div className="flex items-center gap-3 min-w-0">
                <div className="w-10 h-10 rounded-2xl bg-[#007AFF]/15 text-[#007AFF] flex items-center justify-center text-xl flex-shrink-0">
                  ⚖️
                </div>
                <div className="min-w-0">
                  <h3 className="text-base sm:text-lg font-bold text-slate-900 dark:text-white flex items-center gap-2 flex-wrap">
                    <span>Tra Cứu 12 Văn Bản Luật & Thặng Số Bán Lẻ</span>
                    <span className="text-[11px] font-mono px-2 py-0.5 rounded-full bg-black/[0.05] dark:bg-white/[0.1] text-slate-600 dark:text-slate-300">
                      Phím W
                    </span>
                  </h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                    Tổng hợp 12 văn bản Pháp Chế Dược & Máy tính Thặng số Điều 136 NĐ 54/2017/NĐ-CP • BY KIETTRAN-D4A
                  </p>
                </div>
              </div>
              <button
                onClick={onClose}
                className="w-8 h-8 rounded-full bg-black/[0.06] dark:bg-white/[0.1] hover:bg-black/[0.12] text-slate-700 dark:text-slate-300 flex items-center justify-center text-sm font-bold apple-press flex-shrink-0"
              >
                ✕
              </button>
            </div>

            {/* Section Switcher Tabs */}
            <div className="mt-4 flex p-1 rounded-2xl bg-black/[0.05] dark:bg-white/[0.08] gap-1">
              <button
                id="law-ref-tab-docs"
                type="button"
                onClick={() => { SoundFX.tick(); setActiveSection('law'); }}
                className={`flex-1 py-2 px-3 rounded-xl text-xs font-bold transition-all apple-press ${
                  activeSection === 'law'
                    ? 'bg-white dark:bg-[#1C1C1E] text-[#007AFF] shadow-sm'
                    : 'text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white'
                }`}
              >
                📜 Tra cứu {LAW_REFERENCE_GROUPS.length} Văn bản Pháp luật
              </button>
              <button
                id="law-ref-tab-markup"
                type="button"
                onClick={() => { SoundFX.tick(); setActiveSection('markup'); }}
                className={`flex-1 py-2 px-3 rounded-xl text-xs font-bold transition-all apple-press ${
                  activeSection === 'markup'
                    ? 'bg-white dark:bg-[#1C1C1E] text-[#007AFF] shadow-sm'
                    : 'text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white'
                }`}
              >
                🧮 Máy tính Thặng số Bán lẻ (Đ136 NĐ 54)
              </button>
            </div>

            {activeSection === 'law' ? (
              <div className="mt-4 space-y-4">
                <div className="flex flex-col sm:flex-row gap-2">
                  <input
                    id="law-ref-search"
                    type="text"
                    value={lawSearch}
                    onChange={e => setLawSearch(e.target.value)}
                    placeholder="Tìm nhanh: 105/2016, NĐ 54, TT 32, Rx, 24 giờ, GPP, KSĐB, dược liệu..."
                    className="flex-1 px-4 py-2.5 rounded-2xl border border-black/[0.08] dark:border-white/[0.12] bg-white dark:bg-[#1C1C1E] text-xs focus:outline-none focus:ring-2 focus:ring-[#007AFF]"
                  />
                  <select
                    aria-label="Lọc theo chương"
                    value={chapterFilter}
                    onChange={e => setChapterFilter(e.target.value)}
                    className="px-3.5 py-2.5 rounded-2xl border border-black/[0.08] dark:border-white/[0.12] bg-white dark:bg-[#1C1C1E] text-xs font-semibold"
                  >
                    <option value="all">Tất cả chương ({LAW_REFERENCE_GROUPS.length} VB)</option>
                    {CHAPTER_META.map(c => (
                      <option key={c.id} value={String(c.id)}>{c.short}</option>
                    ))}
                  </select>
                </div>

                <div className="flex flex-wrap gap-1.5">
                  {filteredDocs.map(g => (
                    <button
                      key={g.id}
                      type="button"
                      onClick={() => { SoundFX.tick(); setActiveDocId(g.id); }}
                      className={`px-3 py-1.5 rounded-full text-xs font-semibold apple-press transition ${
                        activeDoc?.id === g.id
                          ? 'bg-[#007AFF] text-white shadow-sm'
                          : 'bg-black/[0.04] dark:bg-white/[0.08] text-slate-600 dark:text-slate-300 hover:bg-black/[0.08]'
                      }`}
                    >
                      {g.badge}
                    </button>
                  ))}
                </div>

                {activeDoc ? (
                  <div className="space-y-3">
                    <div className="p-3.5 rounded-2xl bg-blue-500/[0.06] dark:bg-blue-500/[0.12] border border-blue-500/20 flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className="px-2 py-0.5 rounded-md font-mono font-bold text-[11px] bg-[#007AFF] text-white">
                            {activeDoc.docCode}
                          </span>
                          <span className="px-2 py-0.5 rounded-md text-[11px] font-semibold bg-black/[0.06] dark:bg-white/[0.1] text-slate-700 dark:text-slate-200">
                            Chương {activeDoc.chapterId}
                          </span>
                        </div>
                        <h4 className="text-sm font-bold text-slate-900 dark:text-white mt-1.5">
                          {activeDoc.name}
                        </h4>
                      </div>
                    </div>

                    <div className="space-y-2.5">
                      {(activeDoc.items || []).map((item, idx) => (
                        <div key={idx} className="p-3.5 rounded-2xl bg-black/[0.02] dark:bg-white/[0.03] border border-black/[0.06] dark:border-white/[0.08] text-xs space-y-1">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <strong className="text-slate-900 dark:text-white">{item.label}</strong>
                            <span className="px-2.5 py-0.5 rounded-full font-mono font-bold text-[11px] bg-[#007AFF]/10 text-[#007AFF] dark:text-[#3898FF]">
                              {item.value}
                            </span>
                          </div>
                          <p className="text-slate-600 dark:text-slate-300 leading-relaxed text-[11px]">{item.note}</p>
                        </div>
                      ))}
                    </div>

                    <button
                      type="button"
                      onClick={() => onFilterQuestions(activeDoc)}
                      className="w-full py-3 px-4 rounded-2xl bg-[#007AFF] hover:bg-[#0062cc] text-white font-bold text-xs shadow-md apple-press flex items-center justify-center gap-2"
                    >
                      <span>🎯</span>
                      <span>Luyện tập ngay câu hỏi nhóm {activeDoc.badge} ({relatedCount} câu)</span>
                    </button>
                  </div>
                ) : (
                  <div className="p-6 text-center text-xs text-slate-500 rounded-2xl bg-black/[0.02] dark:bg-white/[0.03]">
                    Không tìm thấy văn bản phù hợp từ khóa "{lawSearch}".
                  </div>
                )}
              </div>
            ) : (
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 mt-4">
                <div className="lg:col-span-5 p-4 rounded-2xl bg-black/[0.02] dark:bg-white/[0.03] border border-black/[0.06] dark:border-white/[0.08] space-y-3">
                  <div className="flex items-center justify-between gap-2 flex-wrap">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-[#007AFF]">
                      🧮 Tính Giá Bán Lẻ Tối Đa (Đ136)
                    </h4>
                    <span className="text-[10px] text-slate-400">NĐ 54/2017/NĐ-CP</span>
                  </div>
                  <div className="p-2.5 rounded-xl bg-blue-500/[0.07] dark:bg-blue-500/[0.12] text-[11px] font-mono text-slate-700 dark:text-slate-200 leading-relaxed">
                    {RETAIL_MARKUP_RULES.formulaText}
                  </div>

                  <div className="space-y-2.5 text-xs">
                    <div>
                      <label className="text-[11px] font-semibold text-slate-500 block mb-1">
                        Giá mua vào / 1 đơn vị đóng gói nhỏ nhất (VNĐ)
                      </label>
                      <input
                        id="markup-price-input"
                        type="number"
                        min="1"
                        step="any"
                        value={purchasePrice}
                        onChange={e => setPurchasePrice(e.target.value)}
                        placeholder="VD: 4500"
                        className="w-full p-2.5 rounded-xl border border-black/10 dark:border-white/10 bg-white dark:bg-[#1C1C1E] font-mono font-bold"
                      />
                      <div className="flex flex-wrap gap-1 mt-1.5">
                        {[
                          { val: '800', label: '800đ (15%)' },
                          { val: '4500', label: '4.500đ (10%)' },
                          { val: '50000', label: '50k (7%)' },
                          { val: '250000', label: '250k (5%)' },
                          { val: '1500000', label: '1,5tr (2%)' }
                        ].map(preset => (
                          <button
                            key={preset.val}
                            type="button"
                            onClick={() => setPurchasePrice(preset.val)}
                            className={`px-2 py-1 rounded-lg text-[10px] font-semibold apple-press ${
                              String(purchasePrice) === preset.val
                                ? 'bg-[#007AFF] text-white'
                                : 'bg-black/[0.05] dark:bg-white/[0.08] text-slate-600 dark:text-slate-300'
                            }`}
                          >
                            {preset.label}
                          </button>
                        ))}
                      </div>
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                      <div>
                        <label className="text-[11px] font-semibold text-slate-500 block mb-1">
                          Số lượng ĐV nhỏ nhất (tùy chọn)
                        </label>
                        <input
                          id="markup-qty-input"
                          type="number"
                          min="1"
                          step="1"
                          value={unitQty}
                          onChange={e => setUnitQty(e.target.value)}
                          className="w-full p-2 rounded-xl border border-black/10 dark:border-white/10 bg-white dark:bg-[#1C1C1E] font-mono"
                        />
                      </div>
                      <label className="flex items-center gap-2 p-2 rounded-xl bg-black/[0.03] dark:bg-white/[0.05] cursor-pointer text-[11px] leading-tight">
                        <input
                          id="markup-add-vat"
                          type="checkbox"
                          checked={priceExcludesVat}
                          onChange={e => setPriceExcludesVat(e.target.checked)}
                          className="w-4 h-4 accent-[#007AFF] flex-shrink-0"
                        />
                        <span className="text-slate-600 dark:text-slate-300 font-medium">
                          Giá chưa VAT (quy đổi +5% GTGT)
                        </span>
                      </label>
                    </div>
                  </div>

                  {markupCalc && (
                    <div className="p-3.5 rounded-2xl border bg-emerald-500/10 border-emerald-500/30 text-emerald-950 dark:text-emerald-100 text-xs space-y-1.5">
                      <div className="flex items-center justify-between gap-2 flex-wrap">
                        <span className="font-bold">Bậc áp dụng: {markupCalc.tier.rangeLabel}</span>
                        <span className="px-2 py-0.5 rounded-full bg-emerald-600 text-white font-mono font-bold text-[11px]">
                          Trần {markupCalc.tier.maxMarkupPercent}%
                        </span>
                      </div>
                      {priceExcludesVat && (
                        <div className="flex items-center justify-between text-[11px] opacity-85">
                          <span>Giá hóa đơn quy đổi (+5% VAT):</span>
                          <span className="font-mono font-semibold">{formatVnd(markupCalc.effectivePrice)} VNĐ</span>
                        </div>
                      )}
                      <div className="flex items-center justify-between text-[11px]">
                        <span>Thặng số tối đa / 1 ĐV nhỏ nhất:</span>
                        <span className="font-mono font-bold">+{formatVnd(markupCalc.maxMarkupPerUnit)} VNĐ</span>
                      </div>
                      <div className="flex items-center justify-between font-bold pt-1 border-t border-emerald-500/20">
                        <span>Giá bán lẻ tối đa / 1 ĐV:</span>
                        <span id="markup-retail-unit-result" className="text-base font-mono text-emerald-700 dark:text-emerald-300">
                          {formatVnd(markupCalc.maxRetailPerUnit)} VNĐ
                        </span>
                      </div>
                      {markupCalc.qty > 1 && (
                        <div className="flex items-center justify-between text-[11px] font-semibold pt-1 border-t border-emerald-500/15">
                          <span>Tổng trần {markupCalc.qty} ĐV nhỏ nhất:</span>
                          <span className="font-mono">{formatVnd(markupCalc.totalRetail)} VNĐ</span>
                        </div>
                      )}
                    </div>
                  )}

                  <p className="text-[11px] text-slate-500 dark:text-slate-400 leading-relaxed">
                    💡 {RETAIL_MARKUP_RULES.vatNote}
                  </p>
                </div>

                <div className="lg:col-span-7 space-y-3">
                  <div className="p-3.5 rounded-2xl bg-black/[0.02] dark:bg-white/[0.03] border border-black/[0.06] dark:border-white/[0.08] space-y-2">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300">
                      📊 Bảng 5 Mức Trần Thặng Số Bán Lẻ (Nhà thuốc BV)
                    </h4>
                    <div className="space-y-1.5">
                      {(RETAIL_MARKUP_RULES.tiers || []).map((t) => {
                        const isActive = markupCalc && markupCalc.tier.id === t.id;
                        return (
                          <div
                            key={t.id}
                            className={`p-2.5 rounded-xl border text-xs flex items-center justify-between gap-2 transition ${
                              isActive
                                ? 'bg-[#007AFF]/10 border-[#007AFF] text-[#007AFF] dark:text-[#3898FF] font-bold'
                                : 'bg-white/60 dark:bg-white/[0.02] border-black/[0.05] dark:border-white/[0.06] text-slate-700 dark:text-slate-300'
                            }`}
                          >
                            <div className="min-w-0">
                              <div className="font-semibold">{t.rangeLabel}</div>
                              <div className="text-[10px] opacity-80 truncate">{t.description}</div>
                            </div>
                            <span className={`px-2.5 py-1 rounded-full font-mono font-bold text-xs flex-shrink-0 ${
                              isActive ? 'bg-[#007AFF] text-white' : 'bg-black/[0.05] dark:bg-white/[0.08]'
                            }`}>
                              ≤ {t.maxMarkupPercent}%
                            </span>
                          </div>
                        );
                      })}
                    </div>
                  </div>

                  <div className="p-3.5 rounded-2xl bg-amber-500/[0.06] dark:bg-amber-500/[0.1] border border-amber-500/20 space-y-2">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-amber-800 dark:text-amber-300">
                      📦 Quy Tắc Đơn Vị Đóng Gói Nhỏ Nhất (Hay Thi Bẫy)
                    </h4>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-[11px]">
                      {(RETAIL_MARKUP_RULES.smallestPackagingUnits || []).map((u, idx) => (
                        <div key={idx} className="p-2 rounded-xl bg-white/80 dark:bg-black/30 border border-amber-500/15">
                          <strong className="block text-slate-900 dark:text-white">{u.dosageForm}</strong>
                          <span className="text-slate-600 dark:text-slate-300">{u.unit}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            )}

            <div className="mt-5 pt-3 border-t border-black/[0.06] dark:border-white/[0.08] flex items-center justify-between text-[11px] text-slate-500 flex-wrap gap-2">
              <span>Hệ thống Tra cứu Pháp Chế Dược • 12 Văn bản & Điều 136 NĐ 54/2017</span>
              <span className="font-semibold">BY KIETTRAN-D4A</span>
            </div>
          </div>
        </div>
      );
    };

"""


def build_handbook_modal_js() -> str:
    return """    // --- 8. LAW HANDBOOK & MNEMONICS MODAL ---
    const LawHandbookModal = ({
      isOpen,
      onClose,
      userMnemonics,
      onSaveCustom,
      onDeleteCustom
    }) => {
      const [search, setSearch] = useState('');
      const [activeCat, setActiveCat] = useState('all');
      const [isAdding, setIsAdding] = useState(false);
      const [title, setTitle] = useState('');
      const [cat, setCat] = useState('ch1');
      const [tags, setTags] = useState('');
      const [pointsText, setPointsText] = useState('');
      const [note, setNote] = useState('');

      const allItems = useMemo(() => [...HANDBOOK_ITEMS, ...(userMnemonics || [])], [userMnemonics]);
      const filtered = useMemo(() => {
        return allItems.filter(it => {
          const matchCat = activeCat === 'all' ? true : activeCat === 'personal' ? it.isCustom : it.category === activeCat;
          if (!matchCat) return false;
          if (!search.trim()) return true;
          const q = search.toLowerCase();
          return (it.title || '').toLowerCase().includes(q)
            || (it.points || []).join(' ').toLowerCase().includes(q)
            || (it.note || '').toLowerCase().includes(q)
            || (it.tags || []).some(t => t.toLowerCase().includes(q));
        });
      }, [allItems, activeCat, search]);

      if (!isOpen) return null;

      const handleCreate = () => {
        if (!title.trim() || !pointsText.trim()) {
          alert('Vui lòng nhập tiêu đề và nội dung ghi nhớ Pháp Chế Dược!');
          return;
        }
        onSaveCustom({
          id: 'custom-' + Date.now(),
          title: title.trim(),
          category: cat,
          categoryName: CHAPTER_META.find(c => ('ch' + c.id) === cat)?.short || 'Cá nhân',
          tags: tags.split(',').map(s => s.trim().toLowerCase()).filter(Boolean),
          points: pointsText.split(/[\\r\\n]+/).map(s => s.trim()).filter(Boolean),
          note: note.trim(),
          isCustom: true
        });
        setTitle('');
        setTags('');
        setPointsText('');
        setNote('');
        setIsAdding(false);
      };

      return (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-5 bg-black/60 backdrop-blur-md">
          <div className="apple-card rounded-[28px] p-5 sm:p-7 max-w-3xl w-full max-h-[92vh] overflow-y-auto relative shadow-2xl">
            <div className="flex items-center justify-between pb-4 border-b border-black/[0.06] dark:border-white/[0.08]">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-2xl bg-amber-500/15 text-amber-600 dark:text-amber-400 flex items-center justify-center text-xl">
                  📜
                </div>
                <div>
                  <h3 className="text-base sm:text-lg font-bold text-slate-900 dark:text-white flex items-center gap-2 flex-wrap">
                    <span>Sổ Tay Tóm Tắt Pháp Chế Dược ({CHAPTER_META.length} Chương)</span>
                    <span className="text-[11px] font-mono px-2 py-0.5 rounded-full bg-black/[0.05] dark:bg-white/[0.1] text-slate-600 dark:text-slate-300">
                      Phím H
                    </span>
                  </h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                    Tổng hợp kiến thức trọng tâm & bẫy thi khớp 100% ngân hàng đề • BY KIETTRAN-D4A
                  </p>
                </div>
              </div>
              <button
                onClick={onClose}
                className="w-8 h-8 rounded-full bg-black/[0.06] dark:bg-white/[0.1] hover:bg-black/[0.12] text-slate-700 dark:text-slate-300 flex items-center justify-center text-sm font-bold apple-press"
              >
                ✕
              </button>
            </div>

            <div className="py-4 space-y-3">
              <div className="flex flex-col sm:flex-row gap-2">
                <input
                  type="text"
                  value={search}
                  onChange={e => setSearch(e.target.value)}
                  placeholder="Tìm nhanh: 105/2016, NĐ 54, thặng số, Rx, 24 giờ, GPP, KSĐB..."
                  className="flex-1 px-4 py-2.5 rounded-2xl border border-black/[0.08] dark:border-white/[0.12] bg-white dark:bg-[#1C1C1E] text-xs focus:outline-none focus:ring-2 focus:ring-[#007AFF]"
                />
                <button
                  onClick={() => setIsAdding(v => !v)}
                  className={`px-4 py-2.5 rounded-2xl text-xs font-bold apple-press ${isAdding ? 'bg-amber-500 text-white' : 'bg-black/[0.05] dark:bg-white/[0.08] text-slate-700 dark:text-slate-200'}`}
                >
                  {isAdding ? '✕ Đóng' : '✍️ Thêm mẹo cá nhân'}
                </button>
              </div>

              <div className="flex items-center gap-1.5 overflow-x-auto scrollbar-none pb-1">
                {[
                  { id: 'all', label: `Tất cả (${allItems.length})` },
                  ...CHAPTER_META.map(c => ({ id: 'ch' + c.id, label: `Chương ${c.id}` })),
                  { id: 'personal', label: `Cá nhân (${userMnemonics?.length || 0})` }
                ].map(c => (
                  <button
                    key={c.id}
                    onClick={() => setActiveCat(c.id)}
                    className={`px-3 py-1 rounded-full text-xs font-semibold whitespace-nowrap apple-press ${
                      activeCat === c.id ? 'bg-amber-500 text-white' : 'bg-black/[0.04] dark:bg-white/[0.08] text-slate-600 dark:text-slate-300'
                    }`}
                  >
                    {c.label}
                  </button>
                ))}
              </div>
            </div>

            {isAdding && (
              <div className="mb-4 p-4 rounded-2xl bg-amber-500/[0.08] border border-amber-500/25 space-y-2.5 text-xs">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  <input type="text" value={title} onChange={e => setTitle(e.target.value)} placeholder="Tiêu đề mẹo nhớ..." className="p-2.5 rounded-xl bg-white dark:bg-[#1C1C1E] border border-amber-500/30" />
                  <select value={cat} onChange={e => setCat(e.target.value)} className="p-2.5 rounded-xl bg-white dark:bg-[#1C1C1E] border border-amber-500/30">
                    {CHAPTER_META.map(c => (
                      <option key={c.id} value={'ch' + c.id}>{c.short}</option>
                    ))}
                  </select>
                </div>
                <input type="text" value={tags} onChange={e => setTags(e.target.value)} placeholder="Từ khóa liên kết câu hỏi (VD: thặng số, kê đơn, gpp, thuốc độc)..." className="w-full p-2.5 rounded-xl bg-white dark:bg-[#1C1C1E] border border-amber-500/30" />
                <textarea rows="3" value={pointsText} onChange={e => setPointsText(e.target.value)} placeholder="Mỗi dòng một ý trọng tâm..." className="w-full p-2.5 rounded-xl bg-white dark:bg-[#1C1C1E] border border-amber-500/30" />
                <input type="text" value={note} onChange={e => setNote(e.target.value)} placeholder="Lưu ý ôn thi thêm (tùy chọn)..." className="w-full p-2.5 rounded-xl bg-white dark:bg-[#1C1C1E] border border-amber-500/30" />
                <div className="flex justify-end gap-2">
                  <button onClick={() => setIsAdding(false)} className="px-3 py-1.5 rounded-xl text-slate-500">Hủy</button>
                  <button onClick={handleCreate} className="px-4 py-1.5 rounded-xl bg-amber-500 text-white font-bold">Lưu mẹo</button>
                </div>
              </div>
            )}

            <div className="space-y-3">
              {filtered.map(item => (
                <div key={item.id} className="p-4 rounded-2xl border border-amber-500/20 bg-amber-500/[0.04] dark:bg-amber-500/[0.08] space-y-2">
                  <div className="flex items-center justify-between gap-2 flex-wrap">
                    <div className="flex items-center gap-2 flex-wrap">
                      <h4 className="text-sm font-bold text-slate-900 dark:text-white">{item.title}</h4>
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-amber-500/15 text-amber-800 dark:text-amber-300">
                        {item.categoryName}
                      </span>
                    </div>
                    {item.isCustom && (
                      <button onClick={() => onDeleteCustom(item.id)} className="px-2 py-0.5 rounded-lg bg-red-500/10 text-red-600 text-xs font-bold">
                        🗑️
                      </button>
                    )}
                  </div>
                  <ul className="space-y-1 text-xs text-slate-700 dark:text-slate-200 leading-relaxed list-disc pl-4">
                    {(item.points || []).map((pt, i) => <li key={i}>{pt}</li>)}
                  </ul>
                  {item.note && (
                    <p className="text-[11px] text-amber-900 dark:text-amber-200 bg-amber-500/10 px-3 py-2 rounded-xl">
                      <strong>💡 Lưu ý:</strong> {item.note}
                    </p>
                  )}
                </div>
              ))}
            </div>

            <div className="mt-5 pt-3 border-t border-black/[0.06] dark:border-white/[0.08] flex items-center justify-between text-[11px] text-slate-500">
              <span>Sổ tay Pháp Chế Dược • {RAW_QUESTIONS.length} Câu Chuẩn PDF</span>
              <span className="font-semibold">BY KIETTRAN-D4A</span>
            </div>
          </div>
        </div>
      );
    };

"""


def main() -> None:
    html = TEMPLATE_PATH.read_text(encoding="utf-8")
    payload = json.loads(PAYLOAD_PATH.read_text(encoding="utf-8"))
    domain = json.loads(DOMAIN_PATH.read_text(encoding="utf-8"))

    chapter_meta = payload["CHAPTER_META"]
    raw_questions = payload["RAW_QUESTIONS"]
    ranks = domain["ranks"]
    ref_tool = domain["referenceTool"]
    handbook_items = domain["handbookItems"]

    # 1. Head title & favicon
    html = replace_once(
        html,
        "<title>EduQuiz - Ôn Thi Dược Lâm Sàng | BY KIETTRAN-D4A</title>",
        f"<title>{domain['subject']['title']}</title>",
        "title",
    )
    html = replace_once(
        html,
        "<text y='.9em' font-size='90'>🩺</text>",
        "<text y='.9em' font-size='90'>⚖️</text>",
        "favicon",
    )

    # 2. Scoped Storage Keys + SUBJECT_CODE + getUserSyncKey
    sk_block = """    // --- 0. SCOPED STORAGE KEYS (ISOLATED FOR PHÁP CHẾ DƯỢC) ---
    const SUBJECT_CODE = 'pcd';
    const SK = {
      currentIndex: 'eduquiz_pcd_current_index',
      practiceQId: 'eduquiz_pcd_practice_qid',
      practiceAnswers: 'eduquiz_pcd_practice_answers',
      flagged: 'eduquiz_pcd_flagged',
      notes: 'eduquiz_pcd_local_notes',
      blankInputs: 'eduquiz_pcd_blank_inputs',
      tfSelections: 'eduquiz_pcd_tf_selections',
      tfSubmitted: 'eduquiz_pcd_tf_submitted',
      matchingPairs: 'eduquiz_pcd_matching_pairs',
      orderingOrders: 'eduquiz_pcd_ordering_orders',
      orderingSubmitted: 'eduquiz_pcd_ordering_submitted',
      leitnerBoxes: 'eduquiz_pcd_leitner_boxes',
      gamification: 'eduquiz_pcd_gamification',
      timerSettings: 'eduquiz_pcd_timer_settings',
      syncKey: 'eduquiz_pcd_sync_key',
      cloudObjPrefix: 'eduquiz_pcd_cloud_obj_id_',
      customWebUrl: 'eduquiz_pcd_custom_web_url',
      userMnemonics: 'eduquiz_pcd_user_mnemonics',
      darkMode: 'eduquiz_pcd_dark_mode',
      muted: 'eduquiz_pcd_muted',
      autoReveal: 'eduquiz_pcd_auto_reveal'
    };

    const getUserSyncKey = (user) => {
      if (!user || !user.id) return '';
      return `${SUBJECT_CODE}:${String(user.id).toLowerCase()}`;
    };

"""
    html = replace_block(
        html,
        "    // --- 0. SCOPED STORAGE KEYS (ISOLATED FOR DƯỢC LÂM SÀNG) ---",
        "    // --- 1. WEB AUDIO API SOUND SYNTHESIZER ---",
        sk_block,
        "SK block",
    )

    # 3. CHAPTER_META, LAW_REFERENCE_GROUPS, RETAIL_MARKUP_RULES, HANDBOOK_ITEMS, RAW_QUESTIONS
    data_block = (
        "    // --- 2. CANONICAL CHAPTER METADATA & PHÁP CHẾ DƯỢC REFERENCE DATA ---\n"
        f"    const CHAPTER_META = {js_json(chapter_meta, indent=2)};\n\n"
        f"    const LAW_REFERENCE_GROUPS = {js_json(ref_tool['LAW_REFERENCE_GROUPS'], indent=2)};\n\n"
        f"    const RETAIL_MARKUP_RULES = {js_json(ref_tool['retailMarkupRules'], indent=2)};\n\n"
        f"    const HANDBOOK_ITEMS = {js_json(handbook_items, indent=2)};\n\n"
        f"    // --- 3. RAW QUESTION BANK ({len(raw_questions)} QUESTIONS VERBATIM FROM PCD BANK) ---\n"
        f"    const RAW_QUESTIONS = {js_json(raw_questions)};\n\n"
    )
    html = replace_block(
        html,
        "    // --- 2. CANONICAL CHAPTER METADATA & CLINICAL PHARMACY REFERENCE DATA ---",
        "    // --- 4. CORE HELPER FUNCTIONS (SHARED ACROSS PRACTICE, EXAM, SPACED, MATRIX) ---",
        data_block,
        "data block",
    )

    # 4. IndexedDB & Cloud Sync Key Isolation
    html = replace_once(html, "dbName: 'EduQuizDLSNotesDB',", "dbName: 'EduQuizPCDNotesDB',", "IndexedDB name")
    html = replace_once(
        html,
        "    // --- SUPABASE CLOUD SYNC ENGINE ---",
        "    // --- SUPABASE CLOUD SYNC ENGINE (ISOLATED VIA pcd:<uuid> SYNC KEY) ---",
        "Cloud Sync comment",
    )
    old_normalize = """      normalizeKey(key) {
        if (!key || !key.trim()) return '';
        const trimmed = key.trim();
        const isUuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(trimmed);
        return isUuid ? trimmed.toLowerCase() : trimmed.toUpperCase();
      },"""
    new_normalize = """      normalizeKey(key) {
        if (!key || !key.trim()) return '';
        const trimmed = key.trim();
        const isScopedUuid = /^[a-z0-9_-]+:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(trimmed);
        if (isScopedUuid) return trimmed.toLowerCase();
        const isUuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(trimmed);
        if (isUuid) return `${SUBJECT_CODE}:${trimmed.toLowerCase()}`;
        return trimmed.toUpperCase();
      },"""
    html = replace_once(html, old_normalize, new_normalize, "EduCloudSync.normalizeKey")
    html = replace_once(html, "saved = 'DLS-' + Math.random()", "saved = 'PCD-' + Math.random()", "getSyncKey prefix")

    # 5. Gamification Ranks
    html = replace_block(
        html,
        "    // --- 6. GAMIFICATION RANKS ---",
        "    function getRankInfo(exp) {",
        build_ranks_js(ranks),
        "RANKS block",
    )

    # 6. Reference Tool (W) & Handbook (H)
    html = replace_block(
        html,
        "    // --- 7. CLINICAL LAB REFERENCE & COCKCROFT-GAULT MODAL ---",
        "    // --- 8. CLINICAL HANDBOOK & MNEMONICS MODAL ---",
        build_law_reference_modal_js(),
        "LawReferenceModal",
    )
    html = replace_block(
        html,
        "    // --- 8. CLINICAL HANDBOOK & MNEMONICS MODAL ---",
        "    // --- 9. APPLE CONTROL CENTER POPOVER MENU ---",
        build_handbook_modal_js(),
        "LawHandbookModal",
    )

    # 7. ToolsPopoverMenu
    html = replace_once(
        html,
        "<span>🩺</span> CHUYÊN MÔN DƯỢC LÂM SÀNG",
        "<span>⚖️</span> CHUYÊN MÔN PHÁP CHẾ DƯỢC",
        "Popover group header",
    )
    html = replace_once(
        html,
        """              <div className="w-8 h-8 rounded-lg bg-[#007AFF]/10 text-[#007AFF] flex items-center justify-center text-base flex-shrink-0">
                🧪
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-slate-800 dark:text-slate-100 truncate">
                    Xét nghiệm & Cockcroft-Gault
                  </span>
                  <kbd className="ml-1 text-[9px] font-mono px-1.5 py-0.5 rounded bg-black/[0.06] dark:bg-white/[0.1] text-slate-500 dark:text-slate-400">
                    Phím W
                  </kbd>
                </div>
                <p className="text-[10px] text-slate-500 dark:text-slate-400 truncate">
                  Tính ClCR & tra cứu chỉ số chuẩn Bài 2
                </p>
              </div>""",
        """              <div className="w-8 h-8 rounded-lg bg-[#007AFF]/10 text-[#007AFF] flex items-center justify-center text-base flex-shrink-0">
                ⚖️
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-slate-800 dark:text-slate-100 truncate">
                    Tra cứu Văn bản & Thặng số
                  </span>
                  <kbd className="ml-1 text-[9px] font-mono px-1.5 py-0.5 rounded bg-black/[0.06] dark:bg-white/[0.1] text-slate-500 dark:text-slate-400">
                    Phím W
                  </kbd>
                </div>
                <p className="text-[10px] text-slate-500 dark:text-slate-400 truncate">
                  12 văn bản luật & tính thặng số Đ136
                </p>
              </div>""",
        "Popover W item",
    )
    html = replace_once(
        html,
        """              <div className="w-8 h-8 rounded-lg bg-amber-500/10 text-amber-600 dark:text-amber-400 flex items-center justify-center text-base flex-shrink-0">
                💊
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-slate-800 dark:text-slate-100 truncate">
                    Sổ tay Tương tác & ADR
                  </span>
                  <kbd className="ml-1 text-[9px] font-mono px-1.5 py-0.5 rounded bg-black/[0.06] dark:bg-white/[0.1] text-slate-500 dark:text-slate-400">
                    Phím H
                  </kbd>
                </div>
                <p className="text-[10px] text-slate-500 dark:text-slate-400 truncate">
                  Tóm tắt 6 bài & mẹo nhớ tự soạn
                </p>
              </div>""",
        """              <div className="w-8 h-8 rounded-lg bg-amber-500/10 text-amber-600 dark:text-amber-400 flex items-center justify-center text-base flex-shrink-0">
                📜
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-slate-800 dark:text-slate-100 truncate">
                    Sổ tay Pháp Chế & Bẫy thi
                  </span>
                  <kbd className="ml-1 text-[9px] font-mono px-1.5 py-0.5 rounded bg-black/[0.06] dark:bg-white/[0.1] text-slate-500 dark:text-slate-400">
                    Phím H
                  </kbd>
                </div>
                <p className="text-[10px] text-slate-500 dark:text-slate-400 truncate">
                  Tóm tắt {CHAPTER_META.length} chương & mẹo nhớ tự soạn
                </p>
              </div>""",
        "Popover H item",
    )
    html = replace_once(
        html,
        "Hồ sơ Dược Sĩ & Thành tựu",
        "Hồ sơ Học tập & Thành tựu",
        "Popover profile label",
    )
    html = replace_once(
        html,
        "Hệ thống Dược Lâm Sàng •",
        "Hệ thống Pháp Chế Dược •",
        "Popover footer",
    )

    # 8. AuthScreen copy
    html = replace_once(
        html,
        "// --- 9.5. DƯỢC LÂM SÀNG AUTH SCREEN",
        "// --- 9.5. PHÁP CHẾ DƯỢC AUTH SCREEN",
        "AuthScreen comment",
    )
    html = replace_once(
        html,
        "Hệ Thống Ôn Thi Trắc Nghiệm Dược Lâm Sàng Chuyên Sâu",
        "Hệ Thống Ôn Thi Trắc Nghiệm Pháp Chế Dược Chuyên Sâu",
        "AuthScreen subtitle",
    )
    html = replace_once(
        html,
        "Câu Hỏi Chuẩn Y Khoa",
        "Câu Hỏi Chuẩn Luật Dược",
        "AuthScreen question label",
    )

    # 9. Standalone localStorage keys outside SK (all 3 required)
    html = replace_all_exact(html, "eduquiz_dls_infinite_pen_only", "eduquiz_pcd_infinite_pen_only", 2, "standalone pen_only")
    html = replace_all_exact(html, "eduquiz_dls_infinite_paper_bg", "eduquiz_pcd_infinite_paper_bg", 2, "standalone paper_bg")
    html = replace_all_exact(html, "eduquiz_dls_note_tab", "eduquiz_pcd_note_tab", 2, "standalone note_tab")

    # 10. Startup & logout session cleanup (no legacy DLS prefix left)
    html = replace_all_exact(html, "eduquiz_dls_student_session", "eduquiz_pcd_student_session", 2, "session cleanup")

    # 11. User Sync Key isolation in App (getSession, onAuthStateChange, hydrateAll, handleLogout, AuthScreen callback)
    html = replace_all_exact(
        html,
        """            currentUserRef.current = session.user;
            setCurrentUser(session.user);
            setSyncKey(session.user.id);
            EduCloudSync.setSyncKey(session.user.id);""",
        """            const scopedKey = getUserSyncKey(session.user);
            currentUserRef.current = session.user;
            setCurrentUser(session.user);
            setSyncKey(scopedKey);
            EduCloudSync.setSyncKey(scopedKey);""",
        2,
        "getSession and onAuthStateChange syncKey",
    )
    html = replace_once(
        html,
        "const pullKey = urlSync ? EduCloudSync.normalizeKey(urlSync) : currentUser.id;",
        "const pullKey = urlSync ? EduCloudSync.normalizeKey(urlSync) : getUserSyncKey(currentUser);",
        "hydrateAll pullKey",
    )
    html = replace_once(
        html,
        "await EduCloudSync.push(buildSyncPayload(), currentUser.id);",
        "await EduCloudSync.push(buildSyncPayload(), getUserSyncKey(currentUser));",
        "handleLogout push",
    )
    html = replace_once(
        html,
        """            onAuthSuccess={(user) => {
              currentUserRef.current = user;
              setCurrentUser(user);
              setSyncKey(user.id);
              EduCloudSync.setSyncKey(user.id);
            }}""",
        """            onAuthSuccess={(user) => {
              const scopedKey = getUserSyncKey(user);
              currentUserRef.current = user;
              setCurrentUser(user);
              setSyncKey(scopedKey);
              EduCloudSync.setSyncKey(scopedKey);
            }}""",
        "AuthScreen onAuthSuccess",
    )

    # 12. Filter by Law Reference group & chapter wording
    html = replace_once(
        html,
        """        } else if (activeLabFilter) {
          setPracticeQuestions(RAW_QUESTIONS.filter(q => activeLabFilter.keywords.some(kw => getQuestionSearchText(q).includes(kw))));""",
        """        } else if (activeLabFilter) {
          const kwMatched = RAW_QUESTIONS.filter(q => (activeLabFilter.keywords || []).some(kw => getQuestionSearchText(q).includes(kw)));
          setPracticeQuestions(kwMatched.length > 0 ? kwMatched : (activeLabFilter.chapterId ? RAW_QUESTIONS.filter(q => q.chapter === activeLabFilter.chapterId) : [...RAW_QUESTIONS]));""",
        "handleResetOrder activeLabFilter",
    )
    html = replace_once(
        html,
        """      const handleFilterByLabGroup = (group) => {
        const matched = RAW_QUESTIONS.filter(q => group.keywords.some(kw => getQuestionSearchText(q).includes(kw)));
        if (matched.length > 0) {
          setMode('practice');
          setSelectedChapter('all');
          setActivePracticeFilter(null);
          setActiveLabFilter(group);
          setPracticeQuestions(matched);
          setPracticeIndex(0);
          setIsLabRefOpen(false);
          setShuffleToast(`🧪 Đã lọc ${matched.length} câu hỏi nhóm ${group.badge}!`);
        }
      };""",
        """      const handleFilterByLabGroup = (group) => {
        const kwMatched = RAW_QUESTIONS.filter(q => (group.keywords || []).some(kw => getQuestionSearchText(q).includes(kw)));
        const matched = kwMatched.length > 0
          ? kwMatched
          : (group.chapterId ? RAW_QUESTIONS.filter(q => q.chapter === group.chapterId) : []);
        if (matched.length > 0) {
          setMode('practice');
          setSelectedChapter('all');
          setActivePracticeFilter(null);
          setActiveLabFilter(group);
          setPracticeQuestions(matched);
          setPracticeIndex(0);
          setIsLabRefOpen(false);
          setShuffleToast(`⚖️ Đã lọc ${matched.length} câu hỏi nhóm ${group.badge}!`);
        }
      };""",
        "handleFilterByLabGroup",
    )
    html = replace_once(
        html,
        "Bài ${selectedChapter}!",
        "Chương ${selectedChapter}!",
        "handleShuffleQuestions chapter toast",
    )
    html = replace_once(
        html,
        "const chapLabel = chapMeta ? chapMeta.short : `Bài ${chapterId}`;",
        "const chapLabel = chapMeta ? chapMeta.short : `Chương ${chapterId}`;",
        "handleResetChapterProgress chapLabel",
    )
    html = replace_once(
        html,
        "`ℹ️ ${chapMeta ? chapMeta.short : `Bài ${chapterId}`} hiện chưa có đáp án nào để xóa!`",
        "`ℹ️ ${chapMeta ? chapMeta.short : `Chương ${chapterId}`} hiện chưa có đáp án nào để xóa!`",
        "handleResetChapterProgress empty toast",
    )

    # 13. Backup metadata, handbook matching, fill_blank number-word equiv & review label
    html = replace_once(
        html,
        """    const NUMBER_WORD_EQUIV = {
      'một': '1',
      '1': 'một',
      'ba': '3',
      '3': 'ba'
    };""",
        """    const NUMBER_WORD_EQUIV = {
      'không': '0', '0': 'không',
      'một': '1', '1': 'một',
      'hai': '2', '2': 'hai',
      'ba': '3', '3': 'ba',
      'bốn': '4', '4': 'bốn',
      'năm': '5', '5': 'năm',
      'sáu': '6', '6': 'sáu',
      'bảy': '7', 'bẩy': '7', '7': 'bảy',
      'tám': '8', '8': 'tám',
      'chín': '9', '9': 'chín',
      'mười': '10', '10': 'mười',
      'mười một': '11', '11': 'mười một',
      'mười bốn': '14', '14': 'mười bốn',
      'mười bảy': '17', '17': 'mười bảy',
      'mười chín': '19', '19': 'mười chín',
      'hai mươi hai': '22', '22': 'hai mươi hai',
      'hai mươi tư': '24', '24': 'hai mươi tư'
    };""",
        "NUMBER_WORD_EQUIV",
    )
    html = replace_once(
        html,
        """      const rawTarget = String(targetPart || '').normalize('NFC').replace(/^\\{+|\\}+$/g, '').trim().toLowerCase();
      if (NUMBER_WORD_EQUIV[rawTarget] && normalizeBlankSegment(NUMBER_WORD_EQUIV[rawTarget]) === u) return true;""",
        """      const rawTarget = String(targetPart || '').normalize('NFC').replace(/^\\{+|\\}+$/g, '').trim().toLowerCase().replace(/\\s+/g, ' ');
      const rawUser = String(userPart || '').normalize('NFC').replace(/^\\{+|\\}+$/g, '').trim().toLowerCase().replace(/\\s+/g, ' ');
      const eqT = NUMBER_WORD_EQUIV[rawTarget];
      const eqU = NUMBER_WORD_EQUIV[rawUser];
      if (eqT && normalizeBlankSegment(eqT) === u) return true;
      if (eqU && normalizeBlankSegment(eqU) === t) return true;
      if (eqT && eqU && normalizeBlankSegment(eqT) === normalizeBlankSegment(eqU)) return true;""",
        "singleBlankMatch symmetric number-word equiv",
    )
    html = replace_once(
        html,
        "btnText: 'Ôn 17 câu lưu ý đề gốc'",
        "btnText: 'Ôn các câu lưu ý đề gốc'",
        "Matrix review filter label",
    )
    html = replace_once(
        html,
        "{/* COLLAPSIBLE CLINICAL HANDBOOK HINT */}",
        "{/* COLLAPSIBLE LAW HANDBOOK HINT */}",
        "Handbook hint comment",
    )
    html = replace_once(
        html,
        "appName: 'EduQuiz Dược Lâm Sàng - BY KIETTRAN-D4A',",
        "appName: 'EduQuiz Pháp Chế Dược - BY KIETTRAN-D4A',",
        "Export backup appName",
    )
    html = replace_once(
        html,
        "EduQuiz_DLS_Backup_${syncKey}_${dateStr}.json",
        "EduQuiz_PCD_Backup_${syncKey}_${dateStr}.json",
        "Export backup filename",
    )
    html = replace_once(
        html,
        """      const matchedHandbookItems = useMemo(() => {
        if (!currentQ) return [];
        const fullText = getQuestionSearchText(currentQ);
        return [...CLINICAL_HANDBOOK_ITEMS, ...userCustomMnemonics].filter(m =>
          Array.isArray(m.tags) && m.tags.some(tag => fullText.includes(tag.toLowerCase()))
        );
      }, [currentQ, userCustomMnemonics]);""",
        """      const matchedHandbookItems = useMemo(() => {
        if (!currentQ) return [];
        const fullText = getQuestionSearchText(currentQ);
        const chapterCat = 'ch' + currentQ.chapter;
        const candidates = [...HANDBOOK_ITEMS, ...userCustomMnemonics].filter(m =>
          m.chapterId === currentQ.chapter ||
          m.category === chapterCat ||
          (Array.isArray(m.tags) && m.tags.some(tag => fullText.includes(tag.toLowerCase())))
        );
        return candidates.sort((a, b) => {
          const aOwn = (a.chapterId === currentQ.chapter || a.category === chapterCat) ? 1 : 0;
          const bOwn = (b.chapterId === currentQ.chapter || b.category === chapterCat) ? 1 : 0;
          if (aOwn !== bOwn) return bOwn - aOwn;
          return (b.isCustom ? 1 : 0) - (a.isCustom ? 1 : 0);
        });
      }, [currentQ, userCustomMnemonics]);""",
        "matchedHandbookItems",
    )

    # 14. Dynamic exam quota helpers & UI copy updates
    html = replace_once(
        html,
        "      const studentName = currentUser?.user_metadata?.full_name || currentUser?.email?.split('@')[0] || 'Sinh viên';",
        "      const examQuotaLabel = CHAPTER_META.map(c => c.examQuota).join('-');\n"
        "      const examTotalQuota = CHAPTER_META.reduce((acc, c) => acc + (c.examQuota || 0), 0);\n"
        "      const studentName = currentUser?.user_metadata?.full_name || currentUser?.email?.split('@')[0] || 'Sinh viên';",
        "examQuotaLabel constants",
    )

    # Brand & UI text replacements
    html = replace_all_exact(html, "EduQuiz - Dược Lâm Sàng", "EduQuiz - Pháp Chế Dược", 3, "EduQuiz brand title")
    html = replace_once(html, "                      Dược Lâm Sàng\n", "                      Pháp Chế Dược\n", "Header H1")
    html = replace_once(html, 'title="Xem Hồ Sơ Dược Sĩ & Thành Tựu"', 'title="Xem Hồ Sơ Học Tập & Thành Tựu"', "Profile capsule title")
    html = replace_once(html, 'title="Công cụ Dược Lâm Sàng & Tiện ích • BY KIETTRAN-D4A"', 'title="Công cụ Pháp Chế Dược & Tiện ích • BY KIETTRAN-D4A"', "Tools button title")
    html = replace_once(html, '<span className="hidden 2xl:inline">Lâm Sàng & Tiện Ích</span>', '<span className="hidden 2xl:inline">Pháp Chế & Tiện Ích</span>', "Tools button label")
    html = replace_once(html, "<span>🧪 {activeLabFilter.badge} ({practiceQuestions.length} câu)</span>", "<span>⚖️ {activeLabFilter.badge} ({practiceQuestions.length} câu)</span>", "Active filter badge")
    html = replace_once(html, "giúp ghi nhớ vững kiến thức Dược Lâm Sàng.", "giúp ghi nhớ vững kiến thức Pháp Chế Dược.", "Spaced intro")
    html = replace_once(html, "Chế Độ Thi Thử Dược Lâm Sàng", "Chế Độ Thi Thử Pháp Chế Dược", "Exam intro title")
    html = replace_once(
        html,
        "Mặc định <strong>60 phút – 50 câu hỏi</strong> trích ngẫu nhiên theo tỷ lệ 6 bài (6-6-12-12-8-6), hỗ trợ đầy đủ cả 6 dạng câu hỏi chuẩn PDF • <strong>BY KIETTRAN-D4A</strong>.",
        "Mặc định <strong>60 phút – {examTotalQuota} câu hỏi</strong> trích ngẫu nhiên theo tỷ lệ {CHAPTER_META.length} chương ({examQuotaLabel}), hỗ trợ đầy đủ các dạng câu hỏi chuẩn PDF • <strong>BY KIETTRAN-D4A</strong>.",
        "Exam intro subtitle",
    )
    html = replace_once(html, "🎯 Đề Chuẩn 50 Câu", "🎯 Đề Chuẩn {examTotalQuota} Câu", "Exam scope standard50 title")
    html = replace_once(
        html,
        "60 phút • Phân bổ tỷ lệ 6 bài (6-6-12-12-8-6)",
        "60 phút • Phân bổ {CHAPTER_META.length} chương ({examQuotaLabel})",
        "Exam scope standard50 desc",
    )
    html = replace_once(html, "📑 Thi Theo Bài", "📑 Thi Theo Chương", "Exam scope chapter title")
    html = replace_once(html, "Kiểm tra chuyên sâu 1 bài tự chọn", "Kiểm tra chuyên sâu 1 chương tự chọn", "Exam scope chapter desc")
    html = replace_once(html, "Kết Quả Thi Thử Dược Lâm Sàng", "Kết Quả Thi Thử Pháp Chế Dược", "Exam result title")
    html = replace_once(html, "📊 Phân Tích Độ Thành Thạo Từng Bài (BY KIETTRAN-D4A)", "📊 Phân Tích Độ Thành Thạo Từng Chương (BY KIETTRAN-D4A)", "Exam breakdown title")
    html = replace_once(
        html,
        'placeholder="Ghi chú kiến thức lâm sàng, viết trực tiếp bằng Apple Pencil (Scribble) hoặc bấm Ctrl+V để dán ảnh..."',
        'placeholder="Ghi chú kiến thức Pháp Chế Dược, viết trực tiếp bằng Apple Pencil (Scribble) hoặc bấm Ctrl+V để dán ảnh..."',
        "Note textarea placeholder",
    )
    html = replace_once(html, "💊 Mở Sổ Tay Lâm Sàng (Phím H) →", "📜 Mở Sổ Tay Pháp Chế (Phím H) →", "Handbook banner CTA")

    # Matrix chapter wording
    html = replace_once(html, "`Ngân hàng ${RAW_QUESTIONS.length} câu (${CHAPTER_META.length} bài)`", "`Ngân hàng ${RAW_QUESTIONS.length} câu (${CHAPTER_META.length} chương)`", "Matrix subtitle")
    html = replace_once(html, "Bài {c.id} ({c.count})", "Chương {c.id} ({c.count})", "Matrix chapter filter pill")
    html = replace_once(
        html,
        "↺ Chọn bài muốn xóa đáp án để làm lại (giữ nguyên ghi chú, ghim & EXP):",
        "↺ Chọn chương muốn xóa đáp án để làm lại (giữ nguyên ghi chú, ghim & EXP):",
        "Matrix chapter reset panel title",
    )
    html = replace_once(html, "aria-label=\"Đóng chọn bài làm lại\"", "aria-label=\"Đóng chọn chương làm lại\"", "Matrix chapter reset close aria")
    html = replace_once(html, "↺ Bài {c.id} ({chapDone}/{c.count})", "↺ Chương {c.id} ({chapDone}/{c.count})", "Matrix chapter reset pill")
    html = replace_once(
        html,
        "{matrixChapterFilter !== 'all' ? `↺ Làm lại Bài ${matrixChapterFilter}` : '↺ Làm lại từng bài'}",
        "{matrixChapterFilter !== 'all' ? `↺ Làm lại Chương ${matrixChapterFilter}` : '↺ Làm lại từng chương'}",
        "Matrix reset-chapter-btn label",
    )

    # Modal usages & profile / sync / footer
    html = replace_once(html, "<LabReferenceModal", "<LawReferenceModal", "LawReferenceModal usage")
    html = replace_once(html, "<ClinicalHandbookModal", "<LawHandbookModal", "LawHandbookModal usage")
    html = replace_once(html, "🏆 Hồ Sơ Dược Sĩ & Thành Tựu", "🏆 Hồ Sơ Học Tập & Thành Tựu", "Profile modal title")
    html = replace_all_exact(html, "https://duoc-lam-sang.vercel.app", "https://phap-che-duoc.vercel.app", 2, "Vercel fallback URL")
    html = replace_once(html, 'placeholder="VD: DLS-XXXXXX"', 'placeholder="VD: PCD-XXXXXX"', "Sync key placeholder")
    html = replace_once(
        html,
        "Hệ thống ôn thi Dược Lâm Sàng • <span className=\"text-[#007AFF] font-bold\">BY KIETTRAN-D4A</span> • Ngân hàng {RAW_QUESTIONS.length} câu hỏi ({CHAPTER_META.length} bài chuẩn PDF)",
        "Hệ thống ôn thi Pháp Chế Dược • <span className=\"text-[#007AFF] font-bold\">BY KIETTRAN-D4A</span> • Ngân hàng {RAW_QUESTIONS.length} câu hỏi ({CHAPTER_META.length} chương chuẩn PDF)",
        "Footer line 1",
    )
    html = replace_once(
        html,
        "<strong>W</strong> xét nghiệm & ClCR",
        "<strong>W</strong> văn bản & thặng số",
        "Footer shortcut W",
    )

    # Replace remaining brand/header stethoscope icons with scale icon
    html = replace_all_exact(html, ">\n                🩺\n", ">\n                ⚖️\n", 1, "AuthScreen/Splash stethoscope")
    html = replace_all_exact(html, ">\n                  🩺\n", ">\n                  ⚖️\n", 1, "Header stethoscope")
    html = replace_all_exact(html, ">\n                          🩺\n", ">\n                          ⚖️\n", 1, "Popover stethoscope")
    html = replace_once(html, "<span>🩺</span>\n                    <span className=\"hidden 2xl:inline\">Pháp Chế", "<span>⚖️</span>\n                    <span className=\"hidden 2xl:inline\">Pháp Chế", "Tools button icon")

    # 15. Responsive Header (prevent 640px-1279px iPad/tablet overflow), Dual Timers (prevent 375px mobile overflow), & Hint Banner
    html = replace_once(
        html,
        """                    <span className="hidden sm:inline-flex px-1.5 py-0.5 text-[9px] xl:text-[10px] font-semibold tracking-wide rounded-full bg-blue-500/10 text-[#007AFF] dark:text-[#3898FF] border border-blue-500/20 whitespace-nowrap">
                      BY KIETTRAN-D4A
                    </span>""",
        """                    <span className="hidden md:inline-flex px-1.5 py-0.5 text-[9px] xl:text-[10px] font-semibold tracking-wide rounded-full bg-blue-500/10 text-[#007AFF] dark:text-[#3898FF] border border-blue-500/20 whitespace-nowrap">
                      BY KIETTRAN-D4A
                    </span>""",
        "Header inline badge breakpoint",
    )
    html = replace_once(
        html,
        """                  <span className="text-[8px] min-[360px]:text-[9px] font-semibold text-[#007AFF] dark:text-[#3898FF] block sm:hidden leading-none mt-0.5">
                    BY KIETTRAN-D4A
                  </span>""",
        """                  <span className="text-[8px] min-[360px]:text-[9px] font-semibold text-[#007AFF] dark:text-[#3898FF] block md:hidden leading-none mt-0.5">
                    BY KIETTRAN-D4A
                  </span>""",
        "Header stacked badge breakpoint",
    )
    html = replace_once(
        html,
        """              {/* Desktop Mode Switcher */}
              <div className="hidden sm:flex">
                {renderModeButtons(false)}
              </div>""",
        """              {/* Desktop Mode Switcher */}
              <div className="hidden xl:flex">
                {renderModeButtons(false)}
              </div>""",
        "Header mode switcher xl breakpoint",
    )
    html = replace_once(
        html,
        """            {/* Mobile Mode Segmented Bar */}
            <div className="sm:hidden flex items-center justify-center py-2 px-3 border-t border-black/[0.04] dark:border-white/[0.06] bg-black/[0.02] dark:bg-white/[0.02]">
              {renderModeButtons(true)}
            </div>""",
        """            {/* Mobile & Tablet Mode Segmented Bar */}
            <div className="xl:hidden flex items-center justify-center py-2 px-3 border-t border-black/[0.04] dark:border-white/[0.06] bg-black/[0.02] dark:bg-white/[0.02]">
              {renderModeButtons(true)}
            </div>""",
        "Header mobile/tablet mode bar xl breakpoint",
    )
    html = replace_once(
        html,
        """                    <span className="hidden sm:inline max-w-[110px] xl:max-w-[140px] 2xl:max-w-[180px] truncate">
                      {studentName} <span className="hidden xl:inline text-[10px] opacity-75 font-mono">({studentCode})</span>
                    </span>""",
        """                    <span className="hidden md:inline max-w-[110px] xl:max-w-[140px] 2xl:max-w-[180px] truncate">
                      {studentName} <span className="hidden xl:inline text-[10px] opacity-75 font-mono">({studentCode})</span>
                    </span>""",
        "Header student name md breakpoint",
    )
    html = replace_once(
        html,
        """                  <span className="hidden sm:inline 2xl:hidden">
                    {syncStatus === 'syncing' ? 'Lưu...' : 'Sync'}
                  </span>""",
        """                  <span className="hidden md:inline 2xl:hidden">
                    {syncStatus === 'syncing' ? 'Lưu...' : 'Sync'}
                  </span>""",
        "Header Sync text md breakpoint",
    )
    html = replace_once(
        html,
        """                    <span className="hidden sm:inline 2xl:hidden">Tiện ích</span>""",
        """                    <span className="hidden md:inline 2xl:hidden">Tiện ích</span>""",
        "Header Tools text md breakpoint",
    )
    html = replace_once(
        html,
        """                      <div
                        id="session-timer-bar"
                        className={`px-3 py-2 rounded-2xl border flex items-center gap-2.5 transition-colors ${
                          sessionTimerRemaining <= 60 && !isSessionTimerPaused
                            ? 'bg-rose-500/10 border-rose-500/35'
                            : 'bg-indigo-500/[0.06] dark:bg-indigo-500/[0.12] border-indigo-500/20'
                        }`}
                      >
                        <span className={sessionTimerRemaining <= 60 && !isSessionTimerPaused ? 'animate-pulse text-rose-500 text-sm' : 'text-indigo-500 text-sm'}>⏳</span>
                        <span className="text-[11px] font-bold uppercase tracking-wide text-indigo-700 dark:text-indigo-300 whitespace-nowrap">Toàn bài</span>
                        <span className={`font-mono text-xs sm:text-sm font-black whitespace-nowrap min-w-[52px] ${sessionTimerRemaining <= 60 ? 'text-rose-600 dark:text-rose-400' : 'text-slate-800 dark:text-slate-100'}`}>
                          {formatTime(sessionTimerRemaining)}
                        </span>
                        <div className="flex-1 h-1.5 rounded-full bg-black/[0.06] dark:bg-white/[0.1] overflow-hidden min-w-[40px]">
                          <div
                            className={`h-full rounded-full transition-all duration-300 ${sessionTimerRemaining <= 60 ? 'bg-rose-500' : 'bg-indigo-500'}`}
                            style={{ width: `${Math.max(0, Math.min(100, (sessionTimerRemaining / ((timerConfig.sessionMinutes || 15) * 60)) * 100))}%` }}
                          />
                        </div>
                        <button
                          type="button"
                          onClick={() => setIsSessionTimerPaused(v => !v)}
                          title={isSessionTimerPaused ? 'Tiếp tục đồng hồ toàn bài' : 'Tạm dừng đồng hồ toàn bài'}
                          className="px-2 py-1 rounded-lg bg-black/[0.05] dark:bg-white/[0.08] text-[11px] font-bold"
                        >
                          {isSessionTimerPaused ? '▶️' : '⏸️'}
                        </button>
                        <button
                          type="button"
                          onClick={() => { setSessionTimerRemaining((timerConfig.sessionMinutes || 15) * 60); setIsSessionTimerPaused(false); }}
                          title="Đặt lại đồng hồ toàn bài"
                          className="px-2 py-1 rounded-lg bg-black/[0.05] dark:bg-white/[0.08] text-[11px] font-bold"
                        >
                          ↺
                        </button>
                        <button
                          type="button"
                          onClick={() => { setTempTimerConfig(normalizeTimerConfig(timerConfig)); setIsTimerModalOpen(true); }}
                          title="Cài đặt hẹn giờ"
                          className="px-2 py-1 rounded-lg bg-black/[0.05] dark:bg-white/[0.08] text-[11px] font-bold"
                        >
                          ⚙️
                        </button>
                      </div>""",
        """                      <div
                        id="session-timer-bar"
                        className={`px-2.5 sm:px-3 py-2 rounded-2xl border flex flex-wrap sm:flex-nowrap items-center gap-1.5 sm:gap-2.5 transition-colors ${
                          sessionTimerRemaining <= 60 && !isSessionTimerPaused
                            ? 'bg-rose-500/10 border-rose-500/35'
                            : 'bg-indigo-500/[0.06] dark:bg-indigo-500/[0.12] border-indigo-500/20'
                        }`}
                      >
                        <span className={sessionTimerRemaining <= 60 && !isSessionTimerPaused ? 'animate-pulse text-rose-500 text-sm' : 'text-indigo-500 text-sm'}>⏳</span>
                        <span className="text-[11px] font-bold uppercase tracking-wide text-indigo-700 dark:text-indigo-300 whitespace-nowrap">Toàn bài</span>
                        <span className={`font-mono text-xs sm:text-sm font-black whitespace-nowrap min-w-[40px] sm:min-w-[52px] ${sessionTimerRemaining <= 60 ? 'text-rose-600 dark:text-rose-400' : 'text-slate-800 dark:text-slate-100'}`}>
                          {formatTime(sessionTimerRemaining)}
                        </span>
                        <div className="flex-1 h-1.5 rounded-full bg-black/[0.06] dark:bg-white/[0.1] overflow-hidden min-w-[16px] sm:min-w-[40px]">
                          <div
                            className={`h-full rounded-full transition-all duration-300 ${sessionTimerRemaining <= 60 ? 'bg-rose-500' : 'bg-indigo-500'}`}
                            style={{ width: `${Math.max(0, Math.min(100, (sessionTimerRemaining / ((timerConfig.sessionMinutes || 15) * 60)) * 100))}%` }}
                          />
                        </div>
                        <button
                          type="button"
                          onClick={() => setIsSessionTimerPaused(v => !v)}
                          title={isSessionTimerPaused ? 'Tiếp tục đồng hồ toàn bài' : 'Tạm dừng đồng hồ toàn bài'}
                          className="px-1.5 sm:px-2 py-1 rounded-lg bg-black/[0.05] dark:bg-white/[0.08] text-[11px] font-bold flex-shrink-0"
                        >
                          {isSessionTimerPaused ? '▶️' : '⏸️'}
                        </button>
                        <button
                          type="button"
                          onClick={() => { setSessionTimerRemaining((timerConfig.sessionMinutes || 15) * 60); setIsSessionTimerPaused(false); }}
                          title="Đặt lại đồng hồ toàn bài"
                          className="px-1.5 sm:px-2 py-1 rounded-lg bg-black/[0.05] dark:bg-white/[0.08] text-[11px] font-bold flex-shrink-0"
                        >
                          ↺
                        </button>
                        <button
                          type="button"
                          onClick={() => { setTempTimerConfig(normalizeTimerConfig(timerConfig)); setIsTimerModalOpen(true); }}
                          title="Cài đặt hẹn giờ"
                          className="px-1.5 sm:px-2 py-1 rounded-lg bg-black/[0.05] dark:bg-white/[0.08] text-[11px] font-bold flex-shrink-0"
                        >
                          ⚙️
                        </button>
                      </div>""",
        "Responsive session-timer-bar",
    )
    html = replace_once(
        html,
        """                      <div
                        id="question-timer-bar"
                        className={`px-3 py-2 rounded-2xl border flex items-center gap-2.5 transition-colors ${
                          questionTimedOut || (questionTimerRemaining <= 5 && !isQuestionTimerPaused)
                            ? 'bg-rose-500/10 border-rose-500/35'
                            : 'bg-black/[0.03] dark:bg-white/[0.05] border-black/[0.05] dark:border-white/[0.08]'
                        }`}
                      >
                        <span className={questionTimerRemaining <= 5 && !isQuestionTimerPaused ? 'animate-bounce text-rose-500 text-sm' : 'text-amber-500 text-sm'}>⏱️</span>
                        <span className="text-[11px] font-bold uppercase tracking-wide text-slate-500 dark:text-slate-400 whitespace-nowrap">Câu này</span>
                        <span className={`font-mono text-xs sm:text-sm font-black whitespace-nowrap min-w-[44px] ${questionTimedOut || questionTimerRemaining <= 5 ? 'text-rose-600 dark:text-rose-400' : 'text-slate-800 dark:text-slate-100'}`}>
                          {questionTimedOut ? 'Hết giờ' : `${questionTimerRemaining}s`}
                        </span>
                        <div className="flex-1 h-1.5 rounded-full bg-black/[0.06] dark:bg-white/[0.1] overflow-hidden min-w-[40px]">
                          <div
                            className={`h-full rounded-full transition-all duration-300 ${questionTimedOut || questionTimerRemaining <= 5 ? 'bg-rose-500' : 'bg-amber-500'}`}
                            style={{ width: `${Math.max(0, Math.min(100, (questionTimerRemaining / (timerConfig.questionSeconds || 30)) * 100))}%` }}
                          />
                        </div>
                        <button
                          type="button"
                          onClick={() => { setQuestionTimerRemaining(p => p + 15); setQuestionTimedOut(false); }}
                          title="Cộng thêm 15 giây cho câu này"
                          className="px-2 py-1 rounded-lg bg-emerald-500/15 hover:bg-emerald-500/25 text-emerald-700 dark:text-emerald-300 text-[11px] font-bold whitespace-nowrap"
                        >
                          +15s
                        </button>
                        <button
                          type="button"
                          onClick={() => setIsQuestionTimerPaused(v => !v)}
                          title={isQuestionTimerPaused ? 'Tiếp tục đồng hồ câu' : 'Tạm dừng đồng hồ câu'}
                          className="px-2 py-1 rounded-lg bg-black/[0.05] dark:bg-white/[0.08] text-[11px] font-bold"
                        >
                          {isQuestionTimerPaused ? '▶️' : '⏸️'}
                        </button>
                        <button
                          type="button"
                          onClick={() => { setQuestionTimerRemaining(timerConfig.questionSeconds || 30); setQuestionTimedOut(false); setIsQuestionTimerPaused(false); }}
                          title="Chạy lại đồng hồ câu này"
                          className="px-2 py-1 rounded-lg bg-black/[0.05] dark:bg-white/[0.08] text-[11px] font-bold"
                        >
                          ↺
                        </button>
                        {!timerConfig.sessionEnabled && (
                          <button
                            type="button"
                            onClick={() => { setTempTimerConfig(normalizeTimerConfig(timerConfig)); setIsTimerModalOpen(true); }}
                            title="Cài đặt hẹn giờ"
                            className="px-2 py-1 rounded-lg bg-black/[0.05] dark:bg-white/[0.08] text-[11px] font-bold"
                          >
                            ⚙️
                          </button>
                        )}
                      </div>""",
        """                      <div
                        id="question-timer-bar"
                        className={`px-2.5 sm:px-3 py-2 rounded-2xl border flex flex-wrap sm:flex-nowrap items-center gap-1.5 sm:gap-2.5 transition-colors ${
                          questionTimedOut || (questionTimerRemaining <= 5 && !isQuestionTimerPaused)
                            ? 'bg-rose-500/10 border-rose-500/35'
                            : 'bg-black/[0.03] dark:bg-white/[0.05] border-black/[0.05] dark:border-white/[0.08]'
                        }`}
                      >
                        <span className={questionTimerRemaining <= 5 && !isQuestionTimerPaused ? 'animate-bounce text-rose-500 text-sm' : 'text-amber-500 text-sm'}>⏱️</span>
                        <span className="text-[11px] font-bold uppercase tracking-wide text-slate-500 dark:text-slate-400 whitespace-nowrap">Câu này</span>
                        <span className={`font-mono text-xs sm:text-sm font-black whitespace-nowrap min-w-[32px] sm:min-w-[44px] ${questionTimedOut || questionTimerRemaining <= 5 ? 'text-rose-600 dark:text-rose-400' : 'text-slate-800 dark:text-slate-100'}`}>
                          {questionTimedOut ? 'Hết giờ' : `${questionTimerRemaining}s`}
                        </span>
                        <div className="flex-1 h-1.5 rounded-full bg-black/[0.06] dark:bg-white/[0.1] overflow-hidden min-w-[16px] sm:min-w-[40px]">
                          <div
                            className={`h-full rounded-full transition-all duration-300 ${questionTimedOut || questionTimerRemaining <= 5 ? 'bg-rose-500' : 'bg-amber-500'}`}
                            style={{ width: `${Math.max(0, Math.min(100, (questionTimerRemaining / (timerConfig.questionSeconds || 30)) * 100))}%` }}
                          />
                        </div>
                        <button
                          type="button"
                          onClick={() => { setQuestionTimerRemaining(p => p + 15); setQuestionTimedOut(false); }}
                          title="Cộng thêm 15 giây cho câu này"
                          className="px-1.5 sm:px-2 py-1 rounded-lg bg-emerald-500/15 hover:bg-emerald-500/25 text-emerald-700 dark:text-emerald-300 text-[11px] font-bold whitespace-nowrap flex-shrink-0"
                        >
                          +15s
                        </button>
                        <button
                          type="button"
                          onClick={() => setIsQuestionTimerPaused(v => !v)}
                          title={isQuestionTimerPaused ? 'Tiếp tục đồng hồ câu' : 'Tạm dừng đồng hồ câu'}
                          className="px-1.5 sm:px-2 py-1 rounded-lg bg-black/[0.05] dark:bg-white/[0.08] text-[11px] font-bold flex-shrink-0"
                        >
                          {isQuestionTimerPaused ? '▶️' : '⏸️'}
                        </button>
                        <button
                          type="button"
                          onClick={() => { setQuestionTimerRemaining(timerConfig.questionSeconds || 30); setQuestionTimedOut(false); setIsQuestionTimerPaused(false); }}
                          title="Chạy lại đồng hồ câu này"
                          className="px-1.5 sm:px-2 py-1 rounded-lg bg-black/[0.05] dark:bg-white/[0.08] text-[11px] font-bold flex-shrink-0"
                        >
                          ↺
                        </button>
                        {!timerConfig.sessionEnabled && (
                          <button
                            type="button"
                            onClick={() => { setTempTimerConfig(normalizeTimerConfig(timerConfig)); setIsTimerModalOpen(true); }}
                            title="Cài đặt hẹn giờ"
                            className="px-1.5 sm:px-2 py-1 rounded-lg bg-black/[0.05] dark:bg-white/[0.08] text-[11px] font-bold flex-shrink-0"
                          >
                            ⚙️
                          </button>
                        )}
                      </div>""",
        "Responsive question-timer-bar",
    )
    html = replace_once(
        html,
        """                      <div className="flex items-center gap-2">
                        <span>💡</span>
                        <span className="font-bold">Kiến thức liên quan:</span>
                        <span className="font-medium text-amber-800 dark:text-amber-300">{matchedHandbookItems[0].title}</span>
                      </div>""",
        """                      <div className="flex items-start sm:items-center gap-2 min-w-0 flex-1">
                        <span className="flex-shrink-0">💡</span>
                        <div className="min-w-0 leading-snug">
                          <span className="font-bold whitespace-nowrap mr-1.5">Kiến thức liên quan:</span>
                          <span className="font-medium text-amber-800 dark:text-amber-300">{matchedHandbookItems[0].title}</span>
                        </div>
                      </div>""",
        "Responsive handbook hint banner label",
    )

    # Safety leak checks before writing
    forbidden_patterns = [
        r"eduquiz_dls_",
        r"EduQuizDLSNotesDB",
        r"Dược Lâm Sàng",
        r"Cockcroft",
        r"Creatinin",
        r"tiiny\.site",
        r"\bOTP\b",
        r"Ôn 17 câu",
        r"CLINICAL",
        r"will-change:\s*transform",
        r"data-presets",
        r"data-compact",
    ]
    # Check non-question lines so domain data itself is never altered, while template has 0 leaks
    non_q_lines = "\n".join(
        line for line in html.splitlines() if not line.lstrip().startswith("const RAW_QUESTIONS =")
    )
    leaks = []
    for pat in forbidden_patterns:
        for m in re.finditer(pat, non_q_lines):
            leaks.append((pat, m.group(0)))
    if leaks:
        raise RuntimeError(f"Leak scan failed before writing output: {leaks}")

    OUTPUT_PATH.write_text(html, encoding="utf-8")
    print(f"Generated {OUTPUT_PATH} ({len(html):,} chars, {len(raw_questions)} questions, {len(chapter_meta)} chapters).")


if __name__ == "__main__":
    main()
